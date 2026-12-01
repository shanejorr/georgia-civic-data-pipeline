"""Transform OASIS mortality into deaths_by_cause_georgia_rankable.

Deaths of Georgia residents by underlying cause, grouped into OASIS's Georgia
Rankable Causes (Georgia DPH's own list of 55 mutually exclusive categories),
for Georgia and its 159 counties, 2000-2025: OASIS's age-adjusted death rate
per 100,000 (key metric), its crude death rate per 100,000, the number of
deaths and OASIS's population, overall, by race and ethnicity (platform race
groups) and by sex.

Bronze: the shared directories ``data/bronze/health/oasis/dtt_mortality``
(the Mortality module's GetData responses, ``garank`` cause batches of the
``none``, ``race-eth`` and ``sex`` requests; 14 responses a year: one
``none``, twelve race x ethnicity batches, one ``sex``) and
``data/bronze/health/oasis/dtt_population`` (the Population module's
``none``, ``race-eth`` and ``sex`` responses, for ``num_population``), both
in this topic's ``bronze:`` field in ``topic-status.yaml``. Reading,
decoding, the race mapping and residual, the summary-row cross-checks, the
cell-code handling, the population join, the no-population mask and the
shared prose are the OASIS rate-topic helper
``src/etl/health/oasis/_rate_topic.py``; this file supplies the cause list,
pins and prose, following the pilot (``deaths_by_cause_nchs_rankable``) in
everything else.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 1, "death (underlying cause)", one of
its three cause-grouping topics): deaths, the crude death rate and the
age-adjusted death rate measure the same event; the population is the crude
rate's denominator. YPLL 75 and its rate are family 2
(``premature_death_ypll_georgia_rankable``); SMR significance flags and the
two percent measures are not served.

Key metric (§4c): ``age_adjusted_death_rate_per_100k`` (``rate_per_population``),
with **no ``metric_component``** (decided by Shane 2026-10-27, the precedent
for every age-adjusted rate). ``pooled_rates`` declares
``death_rate_per_100k`` = ``num_deaths`` / ``num_population`` (x 100,000, the
factor its name spells), which ``_rate_topic.check_crude_rate`` proves on
every published crude rate. Pooled crude rates are correct only once
``fix-weighted-rate-scale`` reaches ``health_data``: the topic is not served
before that (run report judgment item, as for the pilot).

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (pinned:
   ``EXPECTED_YEARS``). 2025 is kept, as in the pilot: OASIS marks no year
   provisional and added it on 2026-07-29 (OASIS update log, catalog A1).
2. **The state row is OASIS's ``Georgia`` row.** ``County Summary`` and the
   ``Selected ... Total`` rows are cross-checks only
   (``_rate_topic.check_summary_rows``; counts on the manifest note
   ``summary_row_checks``).
3. **Causes.** The list's total is labelled ``All`` (the request's
   ``CauseParentFirstItem``; the page shows "All Causes") and is every
   death: while designing, its ``none`` rows equalled the NCHS list's ``All
   NCHS Rankable Causes`` in all 160 places, every year 2000-2025, and the
   ``all`` pins (Georgia 2024 96,886, Cobb 4,952) are the pilot's. The 55
   categories are mutually exclusive (DPH: "mutually exclusive groups of ICD
   codes"): OASIS's ``Selected Causes Total`` equals their sum on every
   response, and their sum never exceeds ``all`` (the helper stops
   otherwise). ``exclusive=True``. ``all_other_causes`` = all minus the 55
   (Georgia: 18.8%-26.3% of deaths a year; 21,205 of 96,886 in 2024) is a
   count only; its rates are NULL (OASIS publishes none). OASIS spells
   COVID-19 ``Covid-19`` in this list's responses (``COVID-19`` in
   ``causes.json``); the map uses the response label, and the helper stops
   on any label it does not know or any category missing in a year.
   Gold codes are short snake_case forms of OASIS's labels; OASIS's own "All
   Other ..." categories (within a body system) become ``other_...``, so
   that ``all_other_causes`` (deaths in no category) is never confused with
   them.
4. **Demographics** as the pilot: ``all`` from the ``none`` request; the
   seven platform race groups from race x ethnicity; ``race_unknown`` = all
   minus those seven (deaths only); ``male`` / ``female``.
5. **Cell codes** as the pilot: OASIS never codes a death count (the run
   stops otherwise); rate codes become NULL with a ``null_meaning`` worded
   from the codes present. ``null`` is zero.
5a. **No rate on no population** (decided by Shane 2026-10-28; the helper's
   decision 7, wired as the pilot): where the group has no residents in the
   place OASIS shows rates of 0; the helper NULLs both rates there, keeps
   the death count as published (0 on every masked row) and records each
   column and year as a masked-value event. The 17 published rows with
   population 0 and a death (9 place-group-years: their all row and the
   cause's row) keep OASIS's own ``-2`` rate code, and the one such residual
   row has no rate anyway (manifest note ``no_population_rows_with_events``:
   18 rows);
   ``null_meaning`` quotes the totals ("population 0 and no deaths": the
   helper's wording since data-review-kimi Fix 1), ``no_rate_without_population``
   keeps it enforced and ``limitations`` carries ``NO_POPULATION_SENTENCE``.
6. **Pinned probe values:** Georgia 2024 all causes 96,886 deaths, crude
   864.7, age-adjusted 762.2, and Cobb 2024 4,952 (the pilot's, since
   ``all`` is every death: ``_rate_topic.ALL_CAUSES_DEATH_PINS``); the four
   largest Georgia 2024 categories in
   order (ischemic heart and vascular disease 8,408; hypertension and
   hypertensive heart and renal disease 5,577; other nervous system diseases
   5,324; cerebrovascular disease 5,187) and accidental poisoning 1,944,
   which the prose quotes. ``_rate_topic.assert_pins`` and ``facts`` stop
   the run if any moves.
7. **Race series breaks are caveated, not masked**, with the pilot's pins
   and sentence (``_rate_topic.RACE_BREAK_DEATH_PINS`` and
   ``race_break_death_prose``: all-cause rows, the same deaths in every
   cause list).
8. **``cause`` declares its 57 values** (``CauseList.valid_values``): the
   emitter infers an enum only up to 20 values.
9. **Sex-specific cancers.** OASIS divides breast, cervix/uterus/ovary and
   prostate/testis cancer rates by both sexes unless a sex is selected
   (OASIS's definitions page, "Sex-Specific rates"): the ``all`` and race
   rows' rates are per 100,000 residents, the ``female`` / ``male`` rows'
   per 100,000 of that sex. Kept as published; said in the ``cause``
   description and ``limitations``.
10. **One-cause batch.** Each year's last race x ethnicity batch (``c12``)
   selects only Legal Intervention, so its response has no Cause header; the
   helper's ``decode_file`` fills Cause from the request at its rule
   position (helper decision 8), so the year's batches concatenate (this
   topic's former ``_row_dims_in_rule_order`` wrapper, removed 2026-10-28).
11. **Dementia coding shift, 2014-2016, caveated** (decided by Shane
   2026-10-28; the Detailed review's Judgment Call 1): alzheimers_disease
   rose from 2,042 (2013) to 4,017 (2016) while
   other_mental_behavioral_disorders (mostly unspecified dementia) fell from
   4,626 to 2,716, their sum nearly flat. Here the counterpart is that
   category, not the residual (F03 is in it; G31 in
   other_nervous_system_diseases). One sentence after Data Talk's cut, the
   figures pinned (``DEMENTIA_COUNTERPART``). Then the second move,
   2014-2025 (Shane, 2026-10-29): deaths also moved into senile degeneration
   of the brain (G31.1, 5 deaths in 2013, 3,947 in 2025), so
   other_nervous_system_diseases rose from 1,215 to 5,849 while Alzheimer's
   age-adjusted rate fell from 47.8 (2018) to 30.9 (2025)
   (``rt.dementia_second_move_sentence``; ``SENILE_HOLDER``, pinned).
12. **all_other_causes jumps in 2008, 2012 and 2015** (18,258, 17,979,
   19,719; decided by Shane 2026-10-28): one sentence, as in the NCHS topic,
   the spike years and the years either side pinned (``RESIDUAL_SPIKES``).
13. **Race rows where race or ethnicity is mostly unknown** (Shane,
   2026-10-29, decision 3, every OASIS topic with race rows), as the pilot
   (its decision 11): where race_unknown is more than 20% of a county-year's
   deaths (cause ``all``), each race group's deaths and both rates are NULL
   on every cause of that county-year (``_hospital.mask_unknown_race``;
   manifest note ``unknown_race_masked_place_years``). The rows, their
   population and the all, sex and race_unknown rows stay; Georgia is never
   masked (52 county-years, 2000-2006, the pilot's: ``all`` is every death).
   Applied after the pins and the no-population proof; ``served_facts``
   after it. The cause, race-group and county sums leave the masked rows
   out, ``race_group_counties_bounded_by_georgia`` bounds them, and two
   checks hold the mask both ways.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
(CSV/XLS/XLSX) does not read. Each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is exactly rows x
measures, so no row can be lost silently; ``decode_file`` also stops on a
missing measure or a negative value left after decoding. Rows per response
are on the manifest (``files_processed``), and every decoded row not carried
to gold is recorded as filtered with its reason.

Memory: one response is decoded at a time, and each year is finished
(counts checked, codes counted and dropped, crude rates proved, harmonized,
collision-guarded, deduplicated, geography nulled) before the next is read
(``_rate_topic.build_gold``), so only the finished nine-column rows of
earlier years stay in memory (2.6 million rows in all; another OASIS
transform may run beside this one); gold is exported a year at a time
(``_rate_topic.export_by_year``).

Dedup tie-break: a documented no-op. Each (year, place, group, cause) is
built once (one ``none`` row, one race x ethnicity cell, one sex row, one
residual); ``sort_col`` = ``num_deaths`` would keep the published count if a
key ever repeated, and the collision guard runs first
(``_rate_topic.finish_year``).

§4b masks: decision 5a (the helper's ``mask_no_population_rates``) and
the race mask (decision 13, a quality mask like OASIS's own 20% rule).
Otherwise counts are whole numbers >= 0, rates >= 0 and the crude rate is
exactly deaths / population x 100,000 wherever published; nothing else is
impossible on its scale. Extreme-but-conceivable values are preserved as
published (the highest key-metric value is on the manifest note
``prose_facts``).

Quality checks authored (§15b), as the pilot: crude rate = deaths /
population x 100,000; rates NULL on 1-4 deaths; zero deaths -> rates 0 where
published; no rate where the population is 0
(``_rate_topic.no_population_check``); race_unknown has no population or
rate; all_other_causes has no rate; population present on every other row
and the same on every cause row of a place and group; the 55 causes plus
all_other_causes add to all; the race groups add to all; male + female add
to all; the race groups' and the sexes' populations add to all; counties'
deaths and populations add to Georgia's; the full grid (160 places x 11
groups x 57 causes) every year; covid_19 0 before 2020; tract_geoid NULL;
year >= 2000. The race mask both ways (no race group's figure in a masked
county-year, deaths NULL nowhere else); the sums of deaths leave the masked
rows out, and the race groups' county deaths are bounded by Georgia's.

Usage:
    uv run python -m src.etl.health.oasis.deaths_by_cause_georgia_rankable.transform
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

TOPIC = "deaths_by_cause_georgia_rankable"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_mortality"
GOLD_DIR = Path("data/gold/health/deaths_by_cause_georgia_rankable")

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
# 2. The Georgia rankable cause list (OASIS label -> gold code)
# =============================================================================

# OASIS's Georgia Rankable Causes in the page's order (config/data/causes.json),
# labels as the responses spell them ("Covid-19"; causes.json says
# "COVID-19"). Codes are short snake_case forms of the labels; OASIS's "All
# Other ..." categories (the rest of one body system) become "other_...", so
# the computed all_other_causes (deaths in no category) stands apart.
GA_CAUSES: dict[str, str] = {
    "All": "all",
    "Septicemia": "septicemia",
    "Human Immunodeficiency Virus (HIV) Disease": "hiv_disease",
    "Tuberculosis": "tuberculosis",
    "Meningococcal Infection": "meningococcal_infection",
    "Covid-19": "covid_19",
    "Malignant Neoplasms of Lip, Oral Cavity, Pharynx, and Esophagus": (
        "cancer_lip_oral_cavity_pharynx_esophagus"
    ),
    "Malignant Neoplasm of Stomach": "cancer_stomach",
    "Malignant Neoplasms of Colon, Rectum and Anus": "cancer_colon_rectum_anus",
    "Malignant Neoplasms of Liver and Intrahepatic Bile Ducts": (
        "cancer_liver_and_bile_ducts"
    ),
    "Malignant Neoplasm of Pancreas": "cancer_pancreas",
    "Malignant Neoplasms of the Trachea, Bronchus and Lung": (
        "cancer_trachea_bronchus_lung"
    ),
    "Malignant Melanoma of the Skin": "melanoma_of_skin",
    "Malignant Neoplasm of the Breast": "cancer_breast",
    "Malignant Neoplasm of the Cervix Uteri, Uterus, and Ovary": (
        "cancer_cervix_uterus_ovary"
    ),
    "Malignant Neoplasm of Prostate, and Testis": "cancer_prostate_testis",
    "Malignant Neoplasm of Bladder, Kidney, and Renal Pelvis": (
        "cancer_bladder_kidney_renal_pelvis"
    ),
    "Malignant Neoplasms of Meninges, Brain and Other Parts of Central Nervous "
    "System": "cancer_brain_and_central_nervous_system",
    "Hodgkins Disease": "hodgkins_disease",
    "Leukemia": "leukemia",
    "Anemias": "anemias",
    "Diabetes Mellitus": "diabetes_mellitus",
    "All Other Endocrine, Nutritional and Metabolic Diseases": (
        "other_endocrine_nutritional_metabolic_diseases"
    ),
    "Mental and behavioral disorders due to psychoactive substance use": (
        "substance_use_disorders"
    ),
    "All Other Mental and Behavioral Disorders": "other_mental_behavioral_disorders",
    "Alzheimers Disease": "alzheimers_disease",
    "Parkinsons Disease": "parkinsons_disease",
    "All Other Diseases of the Nervous System": "other_nervous_system_diseases",
    "Essential (Primary) Hypertension and Hypertensive Renal, and Heart Disease": (
        "hypertension_and_hypertensive_heart_and_renal_disease"
    ),
    "Acute Rheumatic Fever and Chronic Rheumatic Heart Diseases": (
        "rheumatic_fever_and_rheumatic_heart_diseases"
    ),
    "Ischemic Heart and Vascular Disease": "ischemic_heart_and_vascular_disease",
    "Cerebrovascular Disease": "cerebrovascular_disease",
    "Influenza": "influenza",
    "Pneumonia": "pneumonia",
    "Asthma": "asthma",
    "All COPD Except Asthma": "copd_except_asthma",
    "Alcoholic Liver Disease": "alcoholic_liver_disease",
    "All Other Chronic Liver Disease and Cirrhosis": (
        "other_chronic_liver_disease_and_cirrhosis"
    ),
    "Nephritis, Nephrotic Syndrome and Nephrosis": (
        "nephritis_nephrotic_syndrome_and_nephrosis"
    ),
    "Infections of Kidney": "infections_of_kidney",
    "All Other Diseases of the Genitourinary System": "other_genitourinary_diseases",
    "Diseases of the Musculoskeletal System and Connective Tissue": (
        "musculoskeletal_and_connective_tissue_diseases"
    ),
    "Certain Conditions Originating in the Perinatal Period": "perinatal_conditions",
    "Congenital Malformations, Deformations and Chromosomal Abnormalities": (
        "congenital_malformations"
    ),
    "SIDS": "sids",
    "Motor Vehicle Crashes": "motor_vehicle_crashes",
    "Falls": "falls",
    "Accidental Discharge of Firearms": "accidental_firearm_discharge",
    "Accidental Drowning and Submersion": "accidental_drowning",
    "Accidental Exposure to Smoke, Fire and Flames": "accidental_smoke_fire_and_flames",
    "Accidental Poisoning and Exposure to Noxious Substances": "accidental_poisoning",
    "Suffocation": "suffocation",
    "All Other Unintentional Injury": "other_unintentional_injury",
    "Intentional Self-Harm (Suicide)": "suicide",
    "Assault (Homicide)": "homicide",
    "Legal Intervention": "legal_intervention",
}
NUM_CATEGORIES = len(GA_CAUSES) - 1  # 55, without the "all" total

CAUSES = rt.CauseList(
    source="Georgia Rankable Causes",
    slug="garank",
    total_label="All",
    codes=GA_CAUSES,
    exclusive=True,
    residual=RESIDUAL,
)
RATE_TOPIC = rt.RateTopic(
    module="mortality", bronze_dir=BRONZE_DIR, measures=MEASURES, causes=CAUSES
)

# Groups of categories the prose names (OASIS's definitions page).
CANCER_CAUSES = [
    c for c in GA_CAUSES.values() if c.startswith("cancer_") or c == "melanoma_of_skin"
] + ["hodgkins_disease", "leukemia"]
INJURY_CAUSES = [
    "motor_vehicle_crashes",
    "falls",
    "accidental_firearm_discharge",
    "accidental_drowning",
    "accidental_smoke_fire_and_flames",
    "accidental_poisoning",
    "suffocation",
    "other_unintentional_injury",
]
# Sex-specific cancers whose all/race rates OASIS divides by both sexes.
SEX_SPECIFIC_CANCERS = [
    "cancer_breast",
    "cancer_cervix_uterus_ovary",
    "cancer_prostate_testis",
]

# =============================================================================
# 3. Gold schema
# =============================================================================

# The gold layout every OASIS rate topic shares (from the helper's RateTopic).
METRIC_COLUMNS = RATE_TOPIC.metric_columns  # key metric, crude, count, population
STANDARD_COLUMNS = RATE_TOPIC.standard_columns
TARGET_TYPES = RATE_TOPIC.target_types
NATURAL_KEYS = RATE_TOPIC.natural_keys
NUM_PLACES = 160  # Georgia + 159 counties
NUM_CAUSE_VALUES = len(CAUSES.valid_values)  # 57: all, 55 categories, residual
ROWS_PER_YEAR = NUM_PLACES * len(rt.DEMOGRAPHICS) * NUM_CAUSE_VALUES

# Georgia 2024's largest categories, in order, and accidental poisoning: the
# description quotes them (facts() checks the order).
TOP_CAUSES_2024 = {
    "ischemic_heart_and_vascular_disease": 8_408,
    "hypertension_and_hypertensive_heart_and_renal_disease": 5_577,
    "other_nervous_system_diseases": 5_324,
    "cerebrovascular_disease": 5_187,
}
POISONING_2024 = 1_944
CAUSE_PINS = [
    rt.state_pin(
        2024,
        "all",
        "ischemic_heart_and_vascular_disease",
        **{COUNT: 8_408, CRUDE: 75.0, KEY_METRIC: 64.6},
    ),
    *[
        rt.state_pin(2024, "all", cause, **{COUNT: n})
        for cause, n in list(TOP_CAUSES_2024.items())[1:]
    ],
    rt.state_pin(
        2024,
        "all",
        "accidental_poisoning",
        **{COUNT: POISONING_2024, CRUDE: 17.4, KEY_METRIC: 17.4},
    ),
]
# all_other_causes for Georgia 2024, quoted in limitations (pinned).
RESIDUAL_2024 = 21_205
# Years in which ischemic_heart_and_vascular_disease is not Georgia's largest
# category, and the one that is: the cause gloss names them (data-review-claude
# Fix 1; facts() checks every year).
ISCHEMIC_NOT_LARGEST = {2020: "covid_19", 2021: "covid_19"}
# Sex-specific cancers' Georgia 2024 age-adjusted rates on the all row and on
# the sex's own row, quoted in limitations (data-review-claude Fix 3): the all
# row divides by both sexes, so it runs well below the per-sex rate.
SEX_CANCER_PINS = [
    rt.state_pin(2024, "all", "cancer_breast", **{KEY_METRIC: 11.5}),
    rt.state_pin(2024, "female", "cancer_breast", **{KEY_METRIC: 20.4}),
    rt.state_pin(2024, "all", "cancer_prostate_testis", **{KEY_METRIC: 8.7}),
    rt.state_pin(2024, "male", "cancer_prostate_testis", **{KEY_METRIC: 20.8}),
]
# Georgia's eight unintentional-injury categories summed, minus the NCHS
# list's "Unintentional Injuries" (both OASIS's own figures, Georgia, all
# groups), in the years they differ; and 2009's two totals, which limitations
# quotes (data-review-claude Fix 2; facts() reads the NCHS responses).
INJURY_GAPS = {2006: -1, 2008: -1, 2009: -22, 2013: -2}
INJURY_2009 = (3_610, 3_632)
NCHS_INJURY_LABEL = "Unintentional Injuries"

# Dementia coding shift (decision 11): unspecified dementia is in
# other_mental_behavioral_disorders. Georgia deaths in
# rt.DEMENTIA_SHIFT_YEARS (2013, 2016), quoted in limitations.
DEMENTIA_COUNTERPART = {"other_mental_behavioral_disorders": (4_626, 2_716)}
# The second dementia move (rt.dementia_second_move_sentence): senile
# degeneration of the brain (G31.1) is in other_nervous_system_diseases;
# its Georgia deaths in rt.DEMENTIA_SECOND_MOVE_YEARS (2013, 2025).
SENILE_HOLDER = {"other_nervous_system_diseases": (1_215, 5_849)}
# all_other_causes in the spike years and the years either side (decision
# 12), Georgia, quoted in limitations.
RESIDUAL_SPIKES = {
    2007: 16_242,
    2008: 18_258,
    2009: 16_923,
    2011: 16_462,
    2012: 17_979,
    2013: 17_376,
    2014: 17_383,
    2015: 19_719,
    2016: 17_976,
}

# Every pin: the all-cause probes (the pilot's: `all` is every death, in
# every cause list), this list's causes, the race-series breaks, and the
# dementia and residual caveats. A re-pull that moves one stops the run.
# Rates compare at OASIS's 0.1.
PINS = [
    *rt.ALL_CAUSES_DEATH_PINS,
    *CAUSE_PINS,
    *SEX_CANCER_PINS,
    *rt.RACE_BREAK_DEATH_PINS,
    *rt.dementia_shift_pins(DEMENTIA_COUNTERPART),
    *rt.dementia_second_move_pins(SENILE_HOLDER),
    *rt.residual_spike_pins(RESIDUAL, RESIDUAL_SPIKES),
]
STABLE_FROM = rt.RACE_BREAKS_STABLE_FROM

# Decision 13: the race mask's share is on all causes; it NULLs the race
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
    # The description names Georgia 2024's largest categories in order.
    top = (
        state.filter(
            (pl.col("year") == 2024) & ~pl.col("cause").is_in(["all", RESIDUAL])
        )
        .sort(COUNT, descending=True)
        .head(len(TOP_CAUSES_2024))
    )
    if dict(zip(top["cause"], top[COUNT], strict=True)) != TOP_CAUSES_2024 or (
        top["cause"].to_list() != list(TOP_CAUSES_2024)
    ):
        raise ValueError(
            f"Georgia 2024's largest causes are {top.select('cause', COUNT)}, "
            f"documented {TOP_CAUSES_2024}: update the pins and the prose."
        )
    _check_largest_category(state)
    injury_gaps = _injury_gaps_vs_nchs(state, manifest)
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
        "injury_gaps_vs_nchs": injury_gaps,
    }
    manifest.add_note("prose_facts", out)
    return out


def mask_race(gold: pl.DataFrame, manifest: TransformManifest) -> tuple:
    """Decision 13 on the finished gold: the share on all causes."""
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
    highest = gold.sort(KEY_METRIC, descending=True, nulls_last=True).row(0, named=True)
    return {
        **served_no_population(gold),
        "nonzero_rows": published.height,
        "nonzero_rows_without_rate": published[KEY_METRIC].null_count(),
        "highest_key_metric": {
            k: highest[k]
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


def _check_largest_category(state: pl.DataFrame) -> None:
    """Stop unless ischemic_heart_and_vascular_disease is Georgia's largest
    category every year but those ``ISCHEMIC_NOT_LARGEST`` names (the cause
    gloss says so)."""
    largest = (
        state.filter(~pl.col("cause").is_in(["all", RESIDUAL]))
        .sort(COUNT, descending=True)
        .group_by("year", maintain_order=True)
        .first()
    )
    exceptions = dict(
        largest.filter(pl.col("cause") != "ischemic_heart_and_vascular_disease")
        .select("year", "cause")
        .iter_rows()
    )
    if exceptions != ISCHEMIC_NOT_LARGEST:
        raise ValueError(
            "Years in which ischemic_heart_and_vascular_disease is not Georgia's "
            f"largest category: {exceptions}, documented {ISCHEMIC_NOT_LARGEST}: "
            "update ISCHEMIC_NOT_LARGEST and the cause gloss."
        )


def _injury_gaps_vs_nchs(
    state: pl.DataFrame, manifest: TransformManifest
) -> dict[str, int]:
    """Georgia's eight unintentional-injury categories summed, minus the NCHS
    list's Unintentional Injuries, per year where they differ (both OASIS's
    figures for Georgia, all groups).

    Reads each year's NCHS ``none`` response (the same shared bronze
    directory; a cross-check only, listed on the manifest note
    ``injury_cross_check_files``) and stops unless the gaps and the 2009
    totals are the ones ``limitations`` quotes.
    """
    rules = rt.page_rules(BRONZE_DIR, RATE_TOPIC.module)
    ours = dict(
        state.filter(pl.col("cause").is_in(INJURY_CAUSES))
        .group_by("year")
        .agg(pl.col(COUNT).sum())
        .iter_rows()
    )
    files, gaps, nchs_2009 = [], {}, None
    for year in EXPECTED_YEARS:
        (path,) = rt.response_files(BRONZE_DIR, RATE_TOPIC.module, year, "none", "nchs")
        frame, _ = rt.decode_file(
            path, rules, {MEASURES.count: COUNT}, year=year, fill_dims=["Cause"]
        )
        nchs = frame.filter(
            (pl.col(rt.GEO) == rt.STATE) & (pl.col("Cause") == NCHS_INJURY_LABEL)
        )[COUNT].item()
        files.append(f"{year}/{path.name}")
        if ours[year] != nchs:
            gaps[year] = int(ours[year] - nchs)
        if year == 2009:
            nchs_2009 = int(nchs)
    if gaps != INJURY_GAPS or (ours[2009], nchs_2009) != INJURY_2009:
        raise ValueError(
            f"Unintentional injuries vs NCHS: gaps {gaps}, 2009 "
            f"{(ours[2009], nchs_2009)}; documented {INJURY_GAPS}, {INJURY_2009}: "
            "update the pins and the prose."
        )
    manifest.add_note("injury_cross_check_files", files)
    return {str(k): v for k, v in gaps.items()}


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Deaths by Cause (Georgia Rankable Causes)"
SUMMARY = (
    "Age-adjusted and crude death rates and deaths by Georgia rankable cause "
    "(DPH's list: drug poisoning, crashes, falls, cancer sites and more), race "
    f"and ethnicity, and sex, Georgia and its counties, {YEARS_TEXT} (DPH "
    "OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/mortality"
DEFINITIONS_URL = "https://oasis.state.ga.us/dtt/content/DefMort.html"

# Glosses worth giving in the cause description (other codes read as named),
# from OASIS's definitions page (ICD-10 codes there).
CAUSE_GLOSS = {
    "hiv_disease": "HIV disease",
    "covid_19": "virus identified; 0 before 2020",
    "cancer_trachea_bronchus_lung": "lung cancer",
    "other_endocrine_nutritional_metabolic_diseases": (
        "OASIS's 'All Other' endocrine, nutritional and metabolic diseases: the "
        "chapter except diabetes"
    ),
    "substance_use_disorders": (
        "mental and behavioral disorders due to psychoactive substance use, "
        "mostly alcohol use; not overdoses"
    ),
    "other_mental_behavioral_disorders": (
        "the chapter's other disorders, mostly unspecified and vascular dementia"
    ),
    "other_nervous_system_diseases": (
        "the nervous system chapter except Alzheimer's and Parkinson's"
    ),
    "hypertension_and_hypertensive_heart_and_renal_disease": (
        "essential hypertension and hypertensive heart and renal disease; NCHS "
        "counts hypertensive heart disease in heart disease"
    ),
    "ischemic_heart_and_vascular_disease": (
        "coronary heart disease, including heart attacks, plus atherosclerosis, "
        "aortic aneurysm and other arterial disease; Georgia's largest category "
        "every year except "
        + " and ".join(str(y) for y in sorted(ISCHEMIC_NOT_LARGEST))
        + ", when covid_19 was"
    ),
    "cerebrovascular_disease": "stroke",
    "copd_except_asthma": "COPD, chronic bronchitis and emphysema",
    "other_chronic_liver_disease_and_cirrhosis": "liver disease and cirrhosis not "
    "classed as alcoholic",
    "other_genitourinary_diseases": (
        "the genitourinary chapter except kidney disease and kidney infections"
    ),
    "perinatal_conditions": "certain conditions originating in the perinatal period",
    "congenital_malformations": (
        "congenital malformations, deformations and chromosomal abnormalities"
    ),
    "sids": "sudden infant death syndrome",
    "accidental_poisoning": (
        "accidental poisoning and exposure to noxious substances, mostly "
        "unintentional drug overdoses (DPH: 94% drugs, 4% alcohol)"
    ),
    "other_unintentional_injury": (
        "every other unintentional injury; with the seven before it, OASIS's "
        "unintentional injuries (a few deaths short of the NCHS list's total in "
        "four years; see limitations)"
    ),
    "suicide": "intentional self-harm, including drug suicides",
    "homicide": "assault",
    "legal_intervention": "injuries by law enforcement and legal executions",
}


def description_text() -> str:
    return (
        "Deaths of Georgia residents by underlying cause, grouped into OASIS's "
        "Georgia rankable causes: Georgia DPH's own list of "
        f"{NUM_CATEGORIES} mutually exclusive categories, plus {RESIDUAL} "
        "(deaths in none of them; our calculation) and the all-causes total. "
        f"Georgia and each of its 159 counties, {YEARS_TEXT}, overall, by race "
        "and ethnicity and by sex: the age-adjusted death rate per 100,000 (key "
        "metric), the crude death rate per 100,000, the number of deaths and "
        "the population. Use it for specific injuries and cancers: it splits "
        "them more finely than the national NCHS list "
        "(deaths_by_cause_nchs_rankable). Accidental poisoning (mostly drug "
        f"overdoses; {POISONING_2024:,} Georgia deaths in 2024), motor vehicle "
        "crashes, falls, firearm accidents, drowning, fires and suffocation "
        "are each their own cause, where NCHS has one unintentional-injuries "
        f"category; cancers come in {len(CANCER_CAUSES)} site groups. It "
        "has no heart disease or all-cancer total: heart failure and the cancer "
        f"sites it does not list are in {RESIDUAL}, so use the NCHS list for "
        "those and for comparisons with other states. The NCHS, Georgia "
        "Rankable and OASIS Detailed (deaths_by_cause_detailed) topics count "
        "the same deaths: never add across them."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    lo, hi = f["residual_share_min"], f["residual_share_max"]
    without = f["nonzero_rows_without_rate"] / f["nonzero_rows"]
    sex = {(p["demographic"], p["cause"]): p for p in SEX_CANCER_PINS}
    ((om_cause, (om_before, om_after)),) = DEMENTIA_COUNTERPART.items()
    ((senile_holder, senile_deaths),) = SENILE_HOLDER.items()
    alz_before, alz_after = rt.DEMENTIA_SHIFT_ALZHEIMERS
    # The first six sentences are Data Talk's window (_truncate_at_sentence at
    # 500 characters; check_limitations_cut).
    return (
        "Deaths by Georgia rankable cause and home county; the NCHS and "
        "Detailed topics count the same deaths: never add across them. OASIS "
        "withholds rates on 1-4 deaths (NULL). race_unknown and "
        f"{RESIDUAL} (deaths in no category) are our counts, with no rate. No "
        f"heart disease or all-cancer total. {race_mask_lead(f)}; small groups "
        f"break before {STABLE_FROM}, not trends. Sex-specific cancer "
        "rates on all and race rows divide by both sexes. "
        "Breast, cervix/uterus/ovary and prostate/testis cancer rates on the "
        "all and race rows are per 100,000 residents of both sexes (OASIS's "
        "rule), so they run well below the per-woman or per-man rates "
        f"(Georgia {sex[('all', 'cancer_breast')]['year']}, age-adjusted: breast "
        f"{sex[('all', 'cancer_breast')][KEY_METRIC]} on the all row against "
        f"{sex[('female', 'cancer_breast')][KEY_METRIC]} on the female row; "
        f"prostate and testis {sex[('all', 'cancer_prostate_testis')][KEY_METRIC]} "
        f"against {sex[('male', 'cancer_prostate_testis')][KEY_METRIC]} on the "
        "male row): use the female or male row for those. "
        f"{RESIDUAL} counts the deaths in none of the {NUM_CATEGORIES} "
        f"categories (Georgia 2024: {f['residual_2024']:,}). Compare with the "
        "age-adjusted rate, never by adding rates. "
        f"{rt.AGE_ADJUSTED_SENTENCE} {fitted(rt.SUPPRESSION_SENTENCE, SMALL_CELL)} "
        f"{no_population_sentence(f)} {without:.0%} of rows with at least one "
        "death have no age-adjusted rate, mostly 1-4 deaths in small "
        f"counties, small groups and rare causes. {race_prose(f)} "
        f"{rt.POPULATION_SENTENCE} {RESIDUAL} is all minus the "
        f"{NUM_CATEGORIES} categories: {lo:.0%} to {hi:.0%} of Georgia's deaths "
        f"a year, {YEARS_TEXT}. It holds what the list leaves out: heart "
        "failure and other heart disease (beyond ischemic, hypertensive and "
        "rheumatic), ill-defined causes, most digestive and skin disease, "
        "cancer sites not listed, in situ and benign neoplasms, injuries of "
        "undetermined intent (including drug overdoses of undetermined "
        "intent), complications of medical care and pregnancy. "
        f"{rt.residual_spike_sentence(RESIDUAL, RESIDUAL_SPIKES)} For all heart "
        "disease or all cancers use the NCHS list's diseases_of_heart and "
        "malignant_neoplasms (deaths_by_cause_nchs_rankable); never sum this "
        "list's categories for them. The eight unintentional-injury categories "
        "(motor_vehicle_crashes through other_unintentional_injury) together "
        "cover unintentional injuries by OASIS's definitions; their Georgia "
        "total matches the NCHS list's unintentional_injuries except in "
        + ", ".join(str(y) for y in sorted(INJURY_GAPS))
        + f" (2009: {INJURY_2009[0]:,} against {INJURY_2009[1]:,}), so OASIS's "
        "own figures differ slightly between the lists. accidental_poisoning "
        "excludes drug suicides (in suicide) and homicides (in homicide). "
        "hypertension_and_hypertensive_heart_and_renal_disease includes "
        "hypertensive heart disease, which NCHS counts in heart disease, and "
        "ischemic_heart_and_vascular_disease includes atherosclerosis and "
        "aortic aneurysm. covid_19 is 0 before 2020. "
        f"{rt.dementia_shift_lead()}, while {om_cause}, mostly unspecified "
        f"dementia, fell from {om_before:,} to {om_after:,}, so their sum barely "
        f"changed ({alz_before + om_before:,} and {alz_after + om_after:,}): "
        "don't read either series across 2014-2016 as a trend. "
        f"{rt.dementia_second_move_sentence(senile_holder, senile_deaths)} "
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
    """Decision 13 in a clause, inside Data Talk's cut (no full stop)."""
    m = f["race_mask"]
    return (
        f"Race groups are NULL in {m['place_years']} county-years "
        f"({year_runs(m['place_years_by_year'])}) with over 20% unknown race "
        "or ethnicity"
    )


def race_mask_sentence(f: dict) -> str:
    """Decision 13 (after the cut): the shared sentence and its figures."""
    m = f["race_mask"]
    return (
        f"{rt.UNKNOWN_RACE_SENTENCE.format(events=EVENT)} It applies to "
        f"{m['place_years']:,} county-years ({m['counties']} counties, "
        f"{year_runs(m['place_years_by_year'])}, never Georgia), on every "
        "cause: in those years a race group's county deaths can add up to less "
        "than Georgia's race row, which counts every county."
    )


# The helper's race sentence says the race groups add up to all: true wherever
# the race mask leaves them (decision 13).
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
    f"out cause = 'all' and '{RESIDUAL}' (not one cause). For breast, "
    "cervix/uterus/ovary or prostate/testis cancer rates, pin demographic = "
    "'female' or 'male'. Pin demographic = 'all' and cause = 'all' for totals. "
    "For all heart disease or all cancers use deaths_by_cause_nchs_rankable. "
    "The NCHS and Detailed topics count the same deaths: never add figures "
    "across them. Read directly with DuckDB over Parquet."
)


def column_specs(codes: dict[str, dict[str, int]], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    cause_values = ", ".join(
        f"{c} ({CAUSE_GLOSS[c]})" if c in CAUSE_GLOSS else c
        for c in GA_CAUSES.values()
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
            # 57 values: above the emitter's 20-value inference, so authored
            # (it declares the `all` total consumers pin).
            "validValues": CAUSES.valid_values,
            "short_description": "Georgia rankable cause of death",
            "description": (
                "Underlying cause of death, the Georgia rankable categories "
                "(Georgia DPH's own list, finer than NCHS's for injuries and "
                f"cancers) as OASIS lists them: {cause_values}. Plus all "
                "(every death: OASIS's 'All', shown as All Causes) and "
                f"{RESIDUAL} (deaths in none of the {NUM_CATEGORIES} "
                f"categories; our calculation, all minus the {NUM_CATEGORIES}). "
                f"The categories never overlap, and with {RESIDUAL} they add "
                "up to all. There is no heart disease or all-cancer category. "
                "Breast, cervix/uterus/ovary and prostate/testis cancer rates "
                "divide by both sexes except on the male and female rows. "
                f"ICD-10 codes of each: {DEFINITIONS_URL}."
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
                "762.2. The highest, "
                f"{top[KEY_METRIC]:,.1f} ({top['cause']}, {top['demographic']}, "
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
    """Decision 13 keeps the race groups' county deaths tested: per race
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
                f"groups x {NUM_CAUSE_VALUES} causes = {ROWS_PER_YEAR:,} rows."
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
    "NCHS and Detailed",
    "1-4 deaths",
    "all-cancer total",
    "20% unknown race",
    "not trends",
    "both sexes",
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
            f"{rt.SOURCE}, Mortality (Georgia Rankable Causes); {rt.POPULATION_SOURCE}"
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
                "overdose deaths",
                "deaths from drugs",
                "car crash deaths",
                "drowning deaths",
                "suicide deaths",
                "cancer deaths by site",
                "people dying",
                "mortality by cause",
                "death rates by cause",
                "DPH cause list",
            ],
            "es": [
                "muertes por sobredosis",
                "muertes por drogas",
                "muertes por choques",
                "muertes por ahogamiento",
                "suicidio",
                "defunciones por cáncer",
                "mortalidad por causa",
                "muerte por causa",
                "lista de causas DPH",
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
    # Decision 13, after the pins and the no-population proof (they read the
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

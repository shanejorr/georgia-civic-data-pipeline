"""Transform OASIS overdose ER/inpatient visits into drug_overdose_hospital_visits.

Emergency room visits and hospital stays of Georgia residents for a drug
overdose (any drug poisoning of any intent, initial encounter), overall and by
the drugs involved (any opioid, heroin, fentanyl), by setting (ER visits that
did not lead to admission, hospital stays, and both), for Georgia and its 159
counties, 2016-2025: OASIS's age-adjusted visit rate per 100,000 (key
metric), its crude visit rate per 100,000, the number of visits and OASIS's
population, overall, by race and ethnicity (platform race groups) and by sex.

Bronze: the shared directories
``data/bronze/health/oasis/dtt_erinpatientdrugoverdoses`` (the Drug Overdose
ER/Inpatient module's GetData responses: one ``drugoverdose`` batch of all
four drug types per year for each of the ``none``, ``payer``, ``race-eth``,
``ses`` and ``sex`` requests, every response carrying all nine measures) and
``data/bronze/health/oasis/dtt_population`` (the Population module's
``none``, ``race-eth`` and ``sex`` responses, for ``num_population``), both in
this topic's ``bronze:`` field. Reading, decoding, the race mapping, the
summary-row cross-checks, the cell codes, the population join, the
no-population mask and the crude-rate proof are the OASIS rate-topic helper
``src/etl/health/oasis/_rate_topic.py``; the drug tree, the Selected Causes
Total check, the ``drug_type`` rename and the export are
``src/etl/health/oasis/_overdose.py`` (written with ``drug_overdose_deaths``).
What this module adds and no helper covers (the ``setting`` column and the
bronze identity pass) is here; the year loop with its dropped rows is
``_hospital.build_gold``, the fentanyl years ``_overdose``'s pin.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment:
SINGLE TOPIC, family 1 "nonfatal overdose ER visit or hospitalization"): the
nine measures are three settings x (visits, crude rate, age-adjusted rate) of
one event, a hospital encounter for an overdose. The settings partition it
(ER + inpatient = combined), so they are one ``setting`` column with ``all``
its total, not three families; the population is the crude rate's
denominator.

Key metric (§4c): ``age_adjusted_visit_rate_per_100k``
(``rate_per_population``), with **no ``metric_component``** (decided by Shane
2026-10-27, the precedent for every age-adjusted rate). ``pooled_rates``
declares ``visit_rate_per_100k`` = ``num_visits`` / ``num_population`` (x
100,000, the factor its name spells), which ``_rate_topic.check_crude_rate``
proves on every published crude rate of every setting. Pooled crude rates are
correct only once ``fix-weighted-rate-scale`` reaches ``health_data``: not
servable before.

Decisions (the run report lists each as made here):

1. **Years 2016-2025**: the module starts in 2016 (pinned as
   ``EXPECTED_YEARS``). OASIS marks no year provisional.
2. **What a visit is** (OASIS's definitions page, ``DefDERDrug.html``, V1.11,
   read 2026-10-28): any mention of an ICD-10-CM drug poisoning code T36-T50
   (alcohol excluded) whose 6th character is an intent 1-4 (unintentional,
   intentional self-harm, assault, undetermined) and whose 7th character is A
   (initial encounter) or missing. Visits of Georgia residents to Georgia
   non-federal acute-care hospitals, by county of residence and date of
   discharge: visits, not people (a person seen twice counts twice), living
   or dead at discharge (about 1%, OASIS says, died). Said inside Data Talk's
   cut, with "never compare or add to drug_overdose_deaths".
3. **Setting** (``all``, ``er``, ``inpatient``). OASIS's ER visits are
   visits not admitted; its inpatient visits are hospital stays, including
   patients admitted through the ER, who count once; the ER-Inpatient
   (combined) measure is both. ``all`` = ``er`` + ``inpatient`` on every one
   of the 531,300 decoded rows of every response (all five breakdowns,
   summary rows included; :func:`check_bronze`) and on every gold row
   (:func:`check_setting_sum`; contract check), so ``setting`` is additive
   for visits and declared ``non_additive`` only for ``num_population``
   (repeated on every setting row). Built by running the rate helper once
   per measure triple (three ``RateMeasures`` with the same gold columns), so
   each setting's summary rows, crude rates and pins are checked by the
   helper itself; the three frames are stacked with ``setting``.
4. **Drug types** (``drug_type``, as in ``drug_overdose_deaths``): ``all``
   (every overdose visit), ``any_opioid`` (T40.0-T40.4, which from October
   2020 is T40.41-T40.49, and T40.6), ``heroin`` (T40.1) and ``fentanyl``
   (T40.41 only). ``all``, ``any_opioid`` and ``heroin`` cover the death
   topic's ICD-10 codes (T40.0-T40.4 and T40.6; T40.1); ``fentanyl`` is
   **not** the death topic's ``synthetic_opioid_other_than_methadone`` (T40.4,
   tramadol and other synthetic opioids included), so it has its own code.
   The page's tree is pinned (``DRUGS.page``). fentanyl and heroin are within
   any_opioid, within all (contract checks, setting-aware:
   :func:`subset_checks`); ``drug_type`` is ``non_additive``, no residual.
5. **Selected Causes Total is the list's total** (any drug overdose), checked
   on every row of every ``none``/``race-eth``/``sex`` response for each
   setting's triple (``_overdose.check_selected_total_is_total``; cross-check
   only).
6. **No fentanyl rows before 2021** (Shane, 2026-10-29, decision 1: drop
   a row when no value can exist). OASIS identifies fentanyl by ICD-10-CM
   T40.41, a code that began 2020-10-01, and shows 0 fentanyl visits in every
   place, group, setting and breakdown in 2016-2020 (checked on every row of
   every response, :func:`check_bronze`), then 518 in 2021. Those zeros are
   "not identifiable", not real absences (2020 included: October-December
   2020 had the code, yet OASIS shows none; our reading), so the fentanyl
   rows of 2016-2020 are dropped (``_overdose.fentanyl_drop_rules``; until
   2026-10-29 they were NULL). ``_hospital.build_gold`` proves each dropped
   row is 0 with no rate other than 0, records it as filtered and
   re-records the no-population mask for the rows kept. Fentanyl overdoses
   of those years are in ``any_opioid`` and ``all`` (under T40.4) but cannot
   be separated.
7. **Race groups every year.** OASIS's hospital data records ethnicity from
   2016 (KDIDERDrugOD.html), the module's first year, so unlike the
   discharge and ER topics (no ethnicity before 2016) every year carries the
   race groups: Georgia has Hispanic visits every year (647 in 2016, pinned)
   and race_unknown stays under half of its visits (:func:`ethnicity_facts`
   stops otherwise). Unknown ethnicity counts only in ``race_unknown``
   (16.5% of Georgia's visits in 2016, 6.3% in 2023; up to 96% of a
   county's among counties with 100+ visits): its share of Georgia's visits
   and the worst county's are computed and caveated. Some small county
   slices record no ethnicity at all: 167 year x county x drug type x
   setting slices have every visit in ``race_unknown`` (Atkinson 2023: all
   12 overdose visits; Glynn 2019: all 51 any_opioid visits), so every race
   group there shows 0 visits and a published rate of 0. Those zeros mean
   ethnicity went unrecorded; pinned and caveated by
   :func:`all_unknown_facts` (review 2026-10-28). Where unknown ethnicity is
   more than 20% of a county-year's overdose visits, the race groups are
   masked (decision 11), which covers most of those slices.
8. **Demographics, cell codes, no-population mask** as in every OASIS rate
   topic (helper decisions 2, 4 and 7). As in the hospital modules, OASIS
   codes the age-adjusted rate ``-2`` on no-population rows itself, so the
   mask touches only the crude rate (checked). Rate codes: ``-5`` (1-4
   visits), ``-2`` (no population, or none in some age group) and, on race
   rows only, ``-3`` (a count above the population in some age group: repeat
   visits). OASIS never codes a visit count (the helper stops otherwise).
9. **Payer and SES rows are not in this topic**: payer counts belong in a
   separate payer topic, SES rows stay in bronze (decided 2026-10-27; OASIS's
   payer and SES "rates" divide by the whole place's population). Their
   responses are decoded (identity checks) and every row recorded as filtered.
10. **Pinned probe values** per setting (``PINS``): Georgia 2024 for each
    setting, the opioid series, the fentanyl start, Fulton and the border
    counties, a race row. ``_rate_topic.assert_pins`` stops the run if any
    moves.

11. **Race rows where race or ethnicity is mostly unknown** (Shane,
    2026-10-29, decision 3): in a county-year whose race_unknown share of
    every overdose visit (drug_type and setting all) is above 20%, every
    known race group's visits and both rates are NULL, for every drug type
    and setting (``_hospital.mask_unknown_race``; manifest note
    ``unknown_race_masked_place_years``). The row, its population and the
    all, sex and race_unknown rows stay; Georgia is never masked. The pins
    are checked before the mask (they quote OASIS); the sums leave the
    masked rows out, and two checks hold the mask both ways.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read. Each response goes through the shared decoder (``_dtt.decode``),
which raises unless the value count is exactly rows x measures, so no row is
lost silently. Rows per response are on the manifest (``files_processed``);
every decoded row not carried to gold is recorded as filtered with its
reason. The three settings' runs read the same responses: the row accounting
comes from the combined (``all``) run, and each run's own cross-check notes
are under ``by_setting``. So each gold-breakdown response is decoded seven
times (the identity pass, then per setting the Selected Causes Total check and
the helper's read) and the population responses three times: the helper reads
one measure triple per run and is shared (not edited here); the files are
small (the run takes about 70 s at 0.6 GB). A multi-triple ``RateTopic`` in
the helper would read each once.

Dedup tie-break: a documented no-op. Each (year, place, group, drug type,
setting) is built once; ``sort_col`` = ``num_visits`` would keep the
published count if a key ever repeated, and the collision guard runs first
(per setting in ``_rate_topic.finish_year``, then on the stacked frame).

§4b masks: two, the helper's no-population mask (decision 8) and the race
mask (decision 11). Otherwise counts are whole numbers >= 0, rates
>= 0 and the crude rate is exactly visits / population x 100,000 wherever
published. Extreme-but-conceivable values (a small group's rate on 5+ visits,
crude rates above 50,000 where one group's few residents have many visits)
are preserved as published.

Quality checks authored (§15b): crude rate = visits / population x 100,000;
rates NULL on 1-4 visits; zero visits -> rates 0 where published; no rate
where the population is 0; race_unknown has no population or rate;
population present and the same on every drug type and setting; all = er +
inpatient; no fentanyl row before 2021; each drug type never exceeds its
parent (any_opioid <= all; heroin and fentanyl <= any_opioid); race groups,
sexes and their populations add to all; counties add to Georgia (visits and
populations; a race group with a masked county is bounded, and the seven
summed exactly, instead); the full grid (160 places x 11 groups x 4 drug types x 3
settings, less fentanyl before 2021) of each year; the race mask both ways;
tract_geoid NULL; year >= 2016. The sums leave out the rows the race mask
NULLs.

Usage:
    uv run python -m src.etl.health.oasis.drug_overdose_hospital_visits.transform
"""

from __future__ import annotations

import gc
import logging
from collections import Counter
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _hospital as hosp
from src.etl.health.oasis import _overdose as od
from src.etl.health.oasis import _rate_topic as rt
from src.utils.crosswalks import load_counties_dimension
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    harmonize_columns,
    validate_output,
)
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "drug_overdose_hospital_visits"
MODULE = "erinpatientdrugoverdoses"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_erinpatientdrugoverdoses"
GOLD_DIR = Path("data/gold/health/drug_overdose_hospital_visits")

# Every year bronze holds (the module starts in 2016); a new year stops the
# run until the dated prose (2025 is the newest year) and the pins are updated.
EXPECTED_YEARS = tuple(range(2016, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST = EXPECTED_YEARS[-1]

COUNT = "num_visits"
CRUDE = "visit_rate_per_100k"
KEY_METRIC = "age_adjusted_visit_rate_per_100k"
POPULATION = rt.POPULATION_COL
SETTING = "setting"
DRUG = od.DRUG_COL
EVENT = "visits"  # the plural noun the shared prose uses


def _measures(prefix: str) -> rt.RateMeasures:
    """One setting's OASIS triple, read into the same gold columns."""
    return rt.RateMeasures(
        count=f"{prefix} Visits",
        crude=f"{prefix} Visit Rate",
        adjusted=f"Age-Adjusted {prefix} Visit Rate",
        count_col=COUNT,
        crude_col=CRUDE,
        adjusted_col=KEY_METRIC,
    )


# Setting gold code -> OASIS measure triple. The combined ER-Inpatient
# measures are the total (`all`); `all` is first so its run records the row
# accounting (build_gold).
SETTING_MEASURES: dict[str, rt.RateMeasures] = {
    "all": _measures("ER-Inpatient"),
    "er": _measures("ER"),
    "inpatient": _measures("Inpatient"),
}
SETTINGS = tuple(SETTING_MEASURES)
MEASURES = SETTING_MEASURES["all"]  # the gold columns are every setting's
# OASIS count measure -> setting code (the bronze identity pass's projection
# and the manifest's `setting` categorical record).
SETTING_LABELS = {m.count: s for s, m in SETTING_MEASURES.items()}

# Breakdowns this module's bronze holds: the rate helper reads the gold ones
# (rt.BREAKDOWNS); the others are decoded only for the identity checks and
# recorded as filtered (decision 9).
NOT_IN_GOLD: dict[str, str] = {
    "payer": (
        "payer_breakdown_not_in_this_topic (payer counts belong in a separate "
        "payer topic; OASIS's payer 'rates' divide by the whole place's "
        "population; summary rows included)"
    ),
    "ses": (
        "ses_breakdown_stays_in_bronze (no SES count topic, decided 2026-10-27; "
        "OASIS's SES 'rates' divide by the whole place's population; summary "
        "rows included)"
    ),
}
BRONZE_BREAKDOWNS = tuple(sorted((*rt.BREAKDOWNS, *NOT_IN_GOLD)))

# =============================================================================
# 2. The drug list (OASIS label -> gold code), pinned to the page
# =============================================================================

TOTAL_LABEL = "ER Visit or hospitalization involving any drug overdose"
ANY_OPIOID_LABEL = "ER Visit or hospitalization involving any opioid overdose"
HEROIN_LABEL = "ER Visit or hospitalization involving a heroin overdose"
FENTANYL_LABEL = "ER Visit or hospitalization involving a Fentanyl overdose"
FENTANYL = od.FENTANYL

# The page's option file (config/data/causesDrugODERInpatient.json), as
# served: the total under "All Opioids" (labelled All Drug Overdoses), then
# the opioid group (its own entry first, labelled All Opioids only, then
# heroin and fentanyl). Parents follow OASIS's ICD-10-CM definitions
# (DefDERDrug.html) and are checked on the data (subset_checks). fentanyl is
# T40.41 only: not the death topic's synthetic_opioid_other_than_methadone
# (T40.4), so it has its own code.
DRUGS = od.DrugTree(
    page={
        "All Opioids": [TOTAL_LABEL],
        "All Opioids Without F-Codes": [ANY_OPIOID_LABEL, HEROIN_LABEL, FENTANYL_LABEL],
    },
    total_label=TOTAL_LABEL,
    codes={
        TOTAL_LABEL: "all",
        ANY_OPIOID_LABEL: "any_opioid",
        HEROIN_LABEL: "heroin",
        FENTANYL_LABEL: FENTANYL,
    },
    parents={"any_opioid": "all", "heroin": "any_opioid", FENTANYL: "any_opioid"},
)
RATE_TOPICS: dict[str, rt.RateTopic] = {
    setting: rt.RateTopic(
        module=MODULE,
        bronze_dir=BRONZE_DIR,
        measures=measures,
        causes=DRUGS.cause_list(),
        first_year=EXPECTED_YEARS[0],
    )
    for setting, measures in SETTING_MEASURES.items()
}

# Decision 6: the first year OASIS identifies a fentanyl visit (ICD-10-CM
# T40.41 began 2020-10-01; _overdose pins it). check_bronze proves every
# fentanyl count before it is 0 and Georgia's is positive from it; the
# helper's drop rules remove the earlier rows (proving them 0 again).
FENTANYL_FROM = od.FENTANYL_RECORDED_FROM
FENTANYL_CODE_START = od.FENTANYL_CODE_START
DROP = od.fentanyl_drop_rules(EXPECTED_YEARS)  # on the helper's `cause`
GOLD_DROP = od.fentanyl_drop_rules(EXPECTED_YEARS, column=DRUG)  # for checks

# =============================================================================
# 3. Gold schema
# =============================================================================

# The rate helper's layout with `cause` renamed `drug_type`, then `setting`.
_STANDARD, _TYPES, _KEYS = od.gold_layout(RATE_TOPICS["all"])


def _with_setting(columns: list[str]) -> list[str]:
    out = list(columns)
    out.insert(out.index(DRUG) + 1, SETTING)
    return out


STANDARD_COLUMNS = _with_setting(_STANDARD)
NATURAL_KEYS = _with_setting(_KEYS)
TARGET_TYPES = {**_TYPES, SETTING: pl.Utf8}
METRIC_COLUMNS = RATE_TOPICS["all"].metric_columns  # key, crude, count, population
DEDUP_KEYS = {
    "state": ["year", "demographic", DRUG, SETTING],
    "county": ["year", "county_fips", "demographic", DRUG, SETTING],
}
NUM_PLACES = 160  # Georgia + 159 counties
ROWS_BY_YEAR = {
    y: NUM_PLACES
    * len(rt.DEMOGRAPHICS)
    * (len(DRUGS.codes) - sum(r.applies(y) for r in DROP))
    * len(SETTINGS)
    for y in EXPECTED_YEARS
}
RATES = (CRUDE, KEY_METRIC)

# Counties of 100+ visits a year whose unknown-ethnicity share ethnicity_facts
# ranks (so a share is not one of a handful of visits).
MIN_COUNTY_VISITS = 100

# County slices (year x county x drug type x setting) with visits that are all
# of unknown ethnicity, so every race group shows 0 visits (and a published
# rate of 0) there: ethnicity unrecorded, not no visits (all_unknown_facts;
# pinned so a re-pull that changes them stops the run).
ALL_UNKNOWN_SLICES = 167
# The only such slice for every overdose visit (drug_type all, setting all):
# Atkinson County 2023, all 12 visits.
ALL_UNKNOWN_EVERY_VISIT = [(2023, "13003", 12)]
# The largest slice: Glynn County 2019, all 51 any_opioid visits.
ALL_UNKNOWN_LARGEST = (2019, "13127", "any_opioid", "all", 51)

# Probe values the prose quotes (pinned per setting on the helper's `cause`
# column, before the rename). Rates compare at OASIS's 0.1.
FULTON, DADE, CATOOSA, WALKER = "13121", "13083", "13047", "13295"
# The counties next to Chattanooga, Tennessee (2024, every overdose visit):
# Dade's 2 visits have no published rate (1-4); the others' crude rates.
DADE_VISITS_2024 = 2
BORDER_2024 = {CATOOSA: ("Catoosa", 73.5), WALKER: ("Walker", 133.4)}
# Georgia, every setting, the opioid types' visits in the years quoted.
OPIOID_SERIES: dict[str, dict[int, int]] = {
    "any_opioid": {2016: 5_369, 2021: 7_556, NEWEST: 4_510},
    "heroin": {2016: 1_208, 2021: 2_350, NEWEST: 173},
    FENTANYL: {FENTANYL_FROM: 518, 2023: 1_861, NEWEST: 1_367},
}
GEORGIA_2024 = {
    "all": {COUNT: 25_738, CRUDE: 229.7, KEY_METRIC: 230.9},
    "er": {COUNT: 16_547, CRUDE: 147.7, KEY_METRIC: 152.8},
    "inpatient": {COUNT: 9_191, CRUDE: 82.0, KEY_METRIC: 78.1},
}
FENTANYL_FIRST = {"all": 518, "er": 336, "inpatient": 182}


def _county_pin(fips: str, year: int, **values) -> dict:
    keys = {"county_fips": fips, "year": year, "demographic": "all", "cause": "all"}
    return keys | values


PINS: dict[str, list[dict]] = {
    setting: [
        rt.state_pin(2024, "all", **GEORGIA_2024[setting]),
        rt.state_pin(
            FENTANYL_FROM, "all", FENTANYL, **{COUNT: FENTANYL_FIRST[setting]}
        ),
    ]
    for setting in SETTINGS
}
PINS["all"] += [
    rt.state_pin(2016, "all", **{COUNT: 24_384}),
    rt.state_pin(2021, "all", **{COUNT: 27_470, KEY_METRIC: 257.6}),
    rt.state_pin(NEWEST, "all", **{COUNT: 25_269}),
    *(
        rt.state_pin(year, "all", drug, **{COUNT: n})
        for drug, series in OPIOID_SERIES.items()
        for year, n in series.items()
    ),
    rt.state_pin(2024, "black", **{COUNT: 8_715, KEY_METRIC: 245.6}),
    rt.state_pin(2016, "hispanic", **{COUNT: 647}),
    _county_pin(FULTON, 2024, **{COUNT: 2_925, KEY_METRIC: 259.8}),
    _county_pin(DADE, 2024, **{COUNT: DADE_VISITS_2024, CRUDE: None, KEY_METRIC: None}),
    *(_county_pin(f, 2024, **{CRUDE: rate}) for f, (_, rate) in BORDER_2024.items()),
]

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def _check_response(frame: pl.DataFrame, year: int, name: str) -> None:
    """One decoded response (the three visit counts, summary rows included):
    no coded count, combined = ER + inpatient on every row, no fentanyl visit
    before FENTANYL_FROM, and (race x ethnicity) no non-Hispanic visit of
    unknown race, so race_unknown is exactly the visits of unknown ethnicity
    (what the prose says). Stops the run otherwise."""
    coded = frame.filter(
        pl.any_horizontal([pl.col(f"{s}{rt.CODE}").is_not_null() for s in SETTINGS])
    )
    if coded.height:
        raise ValueError(f"{name}: coded visit counts {coded.head(5)}")
    unequal = frame.filter(pl.col("all") != pl.col("er") + pl.col("inpatient"))
    if unequal.height:
        raise ValueError(
            f"{name}: ER-Inpatient Visits != ER Visits + Inpatient Visits on "
            f"{unequal.height} rows: {unequal.head(5)}"
        )
    if year < FENTANYL_FROM:
        early = frame.filter(
            (pl.col("Cause") == FENTANYL_LABEL)
            & pl.any_horizontal([pl.col(s) != 0 for s in SETTINGS])
        )
        if early.height:
            raise ValueError(
                f"{name}: fentanyl visits before {FENTANYL_FROM} on {early.height} "
                f"rows; revisit FENTANYL_FROM and the prose: {early.head(5)}"
            )
    if "Race" in frame.columns and "Ethnicity" in frame.columns:
        unknown_race = frame.filter(
            (pl.col("Race") == "Unknown")
            & (pl.col("Ethnicity") == "Not Hispanic")
            & pl.any_horizontal([pl.col(s) != 0 for s in SETTINGS])
        )
        if unknown_race.height:
            raise ValueError(
                f"{name}: non-Hispanic visits of unknown race on "
                f"{unknown_race.height} rows; revisit the race_unknown prose: "
                f"{unknown_race.head(5)}"
            )


def check_bronze(manifest: TransformManifest, years: tuple[int, ...]) -> dict:
    """One pass over every response of every breakdown, the three visit
    counts only (decisions 3, 6 and 9).

    Each response: :func:`_check_response`. Every year: no response outside
    the five breakdowns, and Georgia's fentanyl visits (``none``, every
    setting) positive from FENTANYL_FROM. The payer and SES responses are
    recorded here (bronze rows, file, every row filtered with its reason);
    the gold breakdowns' accounting is the rate helper's. Returns the rows
    checked per breakdown and Georgia's fentanyl series, for the manifest.
    """
    rules = rt.page_rules(BRONZE_DIR, MODULE)
    checked: dict[str, int] = {}
    georgia_fentanyl: dict[str, int] = {}
    for year in years:
        seen: set[str] = set()
        for breakdown in BRONZE_BREAKDOWNS:
            for path in rt.response_files(BRONZE_DIR, MODULE, year, breakdown, od.SLUG):
                seen.add(path.name)
                frame, request = rt.decode_file(
                    path, rules, SETTING_LABELS, year=year, fill_dims=["Cause"]
                )
                _check_response(frame, year, path.name)
                checked[breakdown] = checked.get(breakdown, 0) + frame.height
                if breakdown == "none":
                    row = frame.filter(
                        (pl.col(rt.GEO) == rt.STATE)
                        & (pl.col("Cause") == FENTANYL_LABEL)
                    ).row(0, named=True)
                    georgia_fentanyl[str(year)] = int(row["all"])
                    if year >= FENTANYL_FROM and min(row[s] for s in SETTINGS) <= 0:
                        raise ValueError(f"{year}: Georgia fentanyl visits {row}")
                if breakdown in NOT_IN_GOLD:
                    manifest.record_bronze(year, frame.height)
                    manifest.record_file(
                        Path(path.name),
                        year,
                        breakdown,
                        frame.height,
                        request["Measure"],
                    )
                    manifest.record_filtered(year, frame.height, NOT_IN_GOLD[breakdown])
        extra = sorted(
            {p.name for p in (BRONZE_DIR / str(year)).glob("*.json.gz")} - seen
        )
        if extra:
            raise ValueError(f"{year}: responses outside the known breakdowns: {extra}")
    return {
        "rows_checked_by_breakdown": checked,
        "rows_checked": sum(checked.values()),
        "er_inpatient_equals_er_plus_inpatient": "every row checked",
        "fentanyl_zero_every_row_before": FENTANYL_FROM,
        "race_eth_non_hispanic_unknown_race": "0 on every row",
        "georgia_fentanyl_visits_by_year": georgia_fentanyl,
    }


# The rate helper's per-run notes (one set per setting; the run they come
# from read the same responses with that setting's measure triple).
SETTING_NOTES = (
    "summary_row_checks",
    "source_nulls",
    "crude_rate_reproduced_rows",
    "code_totals",
    "derived_rows",
    "rows_dropped",
    "total_cause_adjusted_codes",
    hosp.ETHNICITY_NOTE,
    rt.NO_POPULATION_EVENTS_NOTE,
)


def _merge_masked(manifest: TransformManifest, events: list[dict]) -> None:
    """Add a setting run's masked-value events to ``manifest``, summing an
    event with the same column, reason and years (the gold column is shared,
    so the sum is the cells NULLed in gold)."""
    for event in events:
        key = (event["column"], event["reason"], event.get("years"))
        for existing in manifest.masked_values:
            if (existing["column"], existing["reason"], existing.get("years")) == key:
                existing["count"] += event["count"]
                break
        else:
            manifest.masked_values.append(dict(event))


def build_setting(
    setting: str, years: tuple[int, ...], manifest: TransformManifest
) -> tuple[pl.DataFrame, dict[str, dict[str, int]], dict]:
    """One setting's gold through the hospital helper's year loop (its own
    measure triple; race groups every year; the fentanyl rows of
    2016-2020 dropped, decision 6).

    The ``all`` run writes into ``manifest`` (row accounting, categoricals,
    masks); the other runs read the same responses into a scratch manifest
    whose masked-value events and dropped rows are merged into
    ``manifest``. Returns the frame (with ``setting``), the rate-code totals
    and the run's notes."""
    topic = RATE_TOPICS[setting]
    own = (
        manifest
        if setting == "all"
        else TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    )
    selected = od.check_selected_total_is_total(topic, years, TOTAL_LABEL)
    frame, codes = hosp.build_gold(
        topic, years, own, race_from=EXPECTED_YEARS[0], drop=DROP
    )
    rt.assert_pins(frame, PINS[setting], topic.measures)
    notes = {
        "measures": topic.measures.columns,
        "selected_causes_total_equals_all_rows_compared": selected,
        "no_population_masked": rt.no_population_masked(own, topic.measures),
        **{k: own.notes.pop(k) for k in SETTING_NOTES if k in own.notes},
    }
    if own is not manifest:
        _merge_masked(manifest, own.masked_values)
        for year, d in notes.get("rows_dropped", {}).get("by_year", {}).items():
            manifest.record_filtered(int(year), d["rows"], od.FENTANYL_REASON)
    return frame.with_columns(pl.lit(setting).alias(SETTING)), codes, notes


def build_gold(
    manifest: TransformManifest, years: tuple[int, ...]
) -> tuple[pl.DataFrame, dict[str, dict[str, int]]]:
    """The page's drug tree and the bronze identities checked, then each
    setting built (:func:`build_setting`), stacked, ``cause`` renamed
    ``drug_type``, the collision guard and dedup run on the full key.
    Returns gold and the rate-code totals over the settings."""
    manifest.add_note(
        "drug_tree_oasis_labels", od.check_page_drug_tree(RATE_TOPICS["all"], DRUGS)
    )
    manifest.add_note("drug_type_parents", DRUGS.parents)
    manifest.add_note("bronze_identities", check_bronze(manifest, years))
    parts, by_setting = [], {}
    totals: dict[str, Counter] = {c: Counter() for c in RATES}
    for setting in SETTINGS:
        frame, codes, by_setting[setting] = build_setting(setting, years, manifest)
        for col, counts in codes.items():
            totals[col].update(counts)
        parts.append(frame)
        del frame
        gc.collect()
    manifest.add_note("by_setting", by_setting)
    code_totals = {
        col: dict(sorted(c.items(), key=lambda kv: int(kv[0])))
        for col, c in totals.items()
    }
    manifest.add_note("code_totals", code_totals)
    manifest.add_note(
        "crude_rate_reproduced_rows",
        sum(n["crude_rate_reproduced_rows"] for n in by_setting.values()),
    )
    # The setting categorical: each OASIS measure triple, named by its count.
    labels = pl.Series(list(SETTING_LABELS))
    manifest.record_categorical(
        SETTING, SETTING_LABELS, labels, labels.replace_strict(SETTING_LABELS)
    )
    gold = od.rename_cause(pl.concat(parts, how="vertical"), manifest)
    (gold,) = harmonize_columns([gold], STANDARD_COLUMNS, TARGET_TYPES)
    # Each setting's keys were guarded and deduplicated by the helper; the
    # stacked frame is guarded again on the full key (setting included).
    # Dedup is a no-op by construction (each key built once); were a key ever
    # repeated, the row with the larger (published) count would be kept.
    assert_no_natural_key_collisions(
        gold, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    gold = deduplicate_by_levels(gold, DEDUP_KEYS, sort_col=COUNT)
    return gold, code_totals


def check_setting_sum(gold: pl.DataFrame) -> int:
    """Stop unless all = er + inpatient (visits) on every gold place, year,
    group and drug type. Returns the groups checked."""
    wide = gold.pivot(
        on=SETTING, index=["year", "county_fips", "demographic", DRUG], values=COUNT
    )
    nulls = pl.col("all").is_null()
    bad = wide.filter(
        (nulls != pl.col("er").is_null())
        | (nulls != pl.col("inpatient").is_null())
        | (pl.col("all") != pl.col("er") + pl.col("inpatient"))
    )
    if bad.height or wide.height * len(SETTINGS) != gold.height:
        raise ValueError(f"all != er + inpatient on {bad.height} rows: {bad.head(5)}")
    return wide.height


def ethnicity_facts(gold: pl.DataFrame) -> dict:
    """race_unknown's share of every overdose visit (setting all): Georgia per
    year, and per year the county (100+ visits) with the largest share.

    Stops unless OASIS records ethnicity in every year (decision 7): Georgia
    has Hispanic visits and fewer than half its visits are race_unknown (the
    hospital modules' pre-2016 years had none and all, respectively)."""
    rows = gold.filter(
        (pl.col(DRUG) == "all")
        & (pl.col(SETTING) == "all")
        & pl.col("demographic").is_in(["all", "hispanic", rt.RACE_UNKNOWN])
    )
    wide = rows.pivot(
        on="demographic", index=["year", "county_fips"], values=COUNT
    ).with_columns(share=pl.col(rt.RACE_UNKNOWN) / pl.col("all"))
    state = wide.filter(pl.col("county_fips").is_null()).sort("year")
    unrecorded = state.filter((pl.col("hispanic") <= 0) | (pl.col("share") >= 0.5))
    if unrecorded.height or state.height != len(EXPECTED_YEARS):
        raise ValueError(f"ethnicity not recorded in some years: {unrecorded}")
    worst = (
        wide.filter(
            pl.col("county_fips").is_not_null() & (pl.col("all") >= MIN_COUNTY_VISITS)
        )
        .sort(["share", "county_fips"], descending=[True, False])
        .group_by("year", maintain_order=True)
        .first()
        .sort("year")
    )
    by_year = dict(state.select("year", "share").iter_rows())
    top = worst.sort(["share", "year"], descending=[True, False]).row(0, named=True)
    return {
        "georgia_race_unknown_share_by_year": {
            str(y): round(s, 6) for y, s in by_year.items()
        },
        "georgia_share_min": [min(by_year, key=by_year.get), min(by_year.values())],
        "georgia_share_max": [max(by_year, key=by_year.get), max(by_year.values())],
        "county_share_max_by_year": {
            str(y): {"county_fips": f, "share": round(s, 6), "visits": int(a)}
            for y, f, s, a in worst.select(
                "year", "county_fips", "share", "all"
            ).iter_rows()
        },
        "county_share_max": {
            k: top[k] for k in ("year", "county_fips", "share", "all")
        },
    }


def all_unknown_facts(gold: pl.DataFrame) -> dict:
    """County slices (year x county x drug type x setting) whose visits are all
    of unknown ethnicity: every race group there shows 0 visits, so its 0 (and
    a published rate of 0) means ethnicity went unrecorded, not no visits.

    Checked against the pins (``ALL_UNKNOWN_*``) and quoted in the
    ethnicity sentence; the race groups' visits there must all be 0."""
    keys = ["year", "county_fips", DRUG, SETTING]
    totals = gold.filter(
        pl.col("county_fips").is_not_null()
        & pl.col("demographic").is_in(["all", rt.RACE_UNKNOWN])
    ).pivot(on="demographic", index=keys, values=COUNT)
    slices = totals.filter(
        (pl.col("all") > 0) & (pl.col(rt.RACE_UNKNOWN) == pl.col("all"))
    ).sort(["all", *keys], descending=[True] + [False] * len(keys))
    known = gold.join(slices.select(keys), on=keys).filter(
        pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS)
    )
    if known.filter(pl.col(COUNT) != 0).height:
        raise ValueError("a race group has visits in an all-unknown slice")
    every = slices.filter((pl.col(DRUG) == "all") & (pl.col(SETTING) == "all"))
    largest = slices.row(0, named=True)
    out = {
        "slices": slices.height,
        "race_group_rows": known.height,
        "race_group_rows_crude_rate_0": known.filter(pl.col(CRUDE) == 0).height,
        "race_group_rows_age_adjusted_rate_0": known.filter(
            pl.col(KEY_METRIC) == 0
        ).height,
        "every_visit": [
            (y, f, int(a))
            for y, f, a in every.sort(["year", "county_fips"])
            .select("year", "county_fips", "all")
            .iter_rows()
        ],
        "largest": (
            largest["year"],
            largest["county_fips"],
            largest[DRUG],
            largest[SETTING],
            int(largest["all"]),
        ),
    }
    pinned = {
        "slices": ALL_UNKNOWN_SLICES,
        "every_visit": ALL_UNKNOWN_EVERY_VISIT,
        "largest": ALL_UNKNOWN_LARGEST,
    }
    changed = {k: (out[k], v) for k, v in pinned.items() if out[k] != v}
    if changed:
        raise ValueError(f"all-unknown-ethnicity slices changed (got, pin): {changed}")
    return out


def _county_names() -> dict[str, str]:
    dim = load_counties_dimension()
    return dict(zip(dim["county_fips"], dim["county_name"], strict=True))


def _top(gold: pl.DataFrame, col: str, names: dict[str, str]) -> dict:
    """The row with the highest ``col`` (ties broken by the natural key, so
    the prose that quotes it is the same every run)."""
    keys = ("year", "county_fips", "demographic", DRUG, SETTING, col, COUNT, POPULATION)
    order = [col, *NATURAL_KEYS]
    row = gold.sort(
        order, descending=[True] + [False] * len(NATURAL_KEYS), nulls_last=True
    ).row(0, named=True)
    return {k: row[k] for k in keys} | {"county_name": names[row["county_fips"]]}


def facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest."""
    groups = check_setting_sum(gold)
    georgia = gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col("demographic") == "all")
        & (pl.col(DRUG) == "all")
    )
    er_share = (
        georgia.pivot(on=SETTING, index="year", values=COUNT)
        .with_columns(share=pl.col("er") / pl.col("all"))
        .sort("year")
    )
    shares = dict(er_share.select("year", "share").iter_rows())
    # On all and sex rows OASIS publishes the age-adjusted rate wherever there
    # are 5+ visits (served_facts counts the rest).
    big = gold.filter(
        (pl.col(COUNT) >= 5)
        & pl.col(KEY_METRIC).is_null()
        & pl.col("demographic").is_in(["all", *rt.SEX_GROUPS])
    )
    if big.height:
        raise ValueError(f"all/sex rows with 5+ visits and no age-adjusted rate: {big}")
    # The no-population mask: the manifest's crude-rate total is exactly the
    # gold rows with no population and no visits, all NULL now; OASIS codes
    # the age-adjusted rate itself there.
    masked = rt.no_population_masked(manifest, MEASURES)
    no_pop = gold.filter((pl.col(POPULATION) == 0) & (pl.col(COUNT) == 0))
    left = gold.filter(
        (pl.col(POPULATION) == 0)
        & pl.any_horizontal([pl.col(c).is_not_null() for c in RATES])
    )
    if left.height or masked != {KEY_METRIC: 0, CRUDE: no_pop.height}:
        raise ValueError(
            f"no-population mask: manifest {masked}, gold {no_pop.height} rows "
            f"({left.height} with a rate)"
        )
    if gold.filter(GOLD_DROP[0].expr()).height:
        raise ValueError("fentanyl rows before FENTANYL_FROM are in gold")
    names = _county_names()
    ethnicity = ethnicity_facts(gold)
    worst = ethnicity["county_share_max"]
    worst["county_name"] = names[worst["county_fips"]]
    unknown = all_unknown_facts(gold)
    unknown["every_visit_names"] = [names[f] for _, f, _ in unknown["every_visit"]]
    unknown["largest_name"] = names[unknown["largest"][1]]
    dade = gold.filter(
        (pl.col("county_fips") == DADE)
        & (pl.col("year") == 2024)
        & (pl.col("demographic") == "all")
        & (pl.col(DRUG) == "all")
        & (pl.col(SETTING) == "all")
    ).row(0, named=True)
    out = {
        "setting_groups_checked": groups,
        "er_share_of_visits_by_year": {str(y): round(s, 4) for y, s in shares.items()},
        "er_share_min": min(shares.values()),
        "er_share_max": max(shares.values()),
        "no_population_masked": masked,
        "fentanyl_rows_dropped": {
            s: n["rows_dropped"]["by_year"]
            for s, n in manifest.notes["by_setting"].items()
        },
        "dade_2024": {COUNT: dade[COUNT], POPULATION: dade[POPULATION]},
        **ethnicity,
        "all_unknown_ethnicity": unknown,
    }
    manifest.add_note("prose_facts", out)
    return out


def served_facts(gold: pl.DataFrame) -> dict:
    """Figures the prose quotes about the served (race-masked) gold: where the
    key metric is NULL beside visits, the highest rates, and how many
    all-unknown slices (:func:`all_unknown_facts`) keep their race rows."""
    names = _county_names()
    # Rows with visits whose key metric OASIS withholds or cannot compute
    # (race_unknown never has a rate); the race rows also carry -2 and -3.
    with_visits = gold.filter(
        (pl.col(COUNT) > 0) & (pl.col("demographic") != rt.RACE_UNKNOWN)
    )
    five = with_visits.filter((pl.col(COUNT) >= 5) & pl.col(KEY_METRIC).is_null())
    keys = ["year", "county_fips", DRUG, SETTING]
    totals = gold.filter(
        pl.col("county_fips").is_not_null()
        & pl.col("demographic").is_in(["all", rt.RACE_UNKNOWN])
    ).pivot(on="demographic", index=keys, values=COUNT)
    slices = totals.filter(
        (pl.col("all") > 0) & (pl.col(rt.RACE_UNKNOWN) == pl.col("all"))
    )
    served = (
        gold.join(slices.select(keys), on=keys)
        .filter(pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS))
        .group_by(keys)
        .agg(pl.col(COUNT).is_not_null().all().alias("kept"))
        .filter(pl.col("kept"))
    )
    return {
        "nonzero_rows": with_visits.height,
        "nonzero_rows_without_rate": with_visits[KEY_METRIC].null_count(),
        "race_rows_5_plus_visits_without_rate": dict(
            sorted(five.group_by("demographic").len().iter_rows())
        ),
        "all_unknown_slices_served": served.height,
        "highest_key_metric": _top(gold, KEY_METRIC, names),
        "highest_crude_rate": _top(gold, CRUDE, names),
    }


def mask_race(gold: pl.DataFrame, manifest: TransformManifest) -> tuple:
    """Decision 11 on the finished gold: the share on every overdose visit."""
    return hosp.mask_unknown_race(
        gold,
        manifest,
        count=COUNT,
        columns=[KEY_METRIC, CRUDE, COUNT],
        total=(pl.col(DRUG) == "all") & (pl.col(SETTING) == "all"),
    )


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Drug Overdose ER Visits and Hospital Stays"
SUMMARY = (
    "Age-adjusted and crude rates and counts of drug overdose ER visits and "
    "hospital stays, all intents, by opioid type, setting, race and ethnicity, "
    f"and sex, Georgia and its counties, {YEARS_TEXT} (DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/erinpatientdrugoverdoses"
DEFINITIONS_URL = "https://oasis.state.ga.us/dtt/content/DefDERDrug.html"
ISSUES_URL = "https://oasis.state.ga.us/dtt/content/KDIDERDrugOD.html"

# What each drug type covers (OASIS's definitions page, ICD-10-CM), for the
# drug_type description.
DRUG_GLOSS = {
    "all": (
        "every overdose visit, OASIS's All Drug Overdoses: any mention of a drug "
        "poisoning, T36-T50 (any over-the-counter, prescription or illicit drug; "
        "alcohol excluded)"
    ),
    "any_opioid": (
        "OASIS's All Opioids: T40.0-T40.4 (from October 2020 T40.41 fentanyl, "
        "T40.42 tramadol and T40.49 other synthetic narcotics replace T40.4), "
        "T40.60 and T40.69: prescription opioid pain relievers such as "
        "oxycodone, hydrocodone and morphine, methadone, heroin, opium and "
        "synthetic opioids such as fentanyl and tramadol"
    ),
    "heroin": "T40.1",
    FENTANYL: (
        f"T40.41 only, a code that began {FENTANYL_CODE_START}: no rows before "
        f"{FENTANYL_FROM} (OASIS shows 0 everywhere; fentanyl overdoses of those "
        "years are in any_opioid and all, under T40.4, but cannot be told "
        "apart); not drug_overdose_deaths' synthetic_opioid_other_than_methadone "
        "(T40.4, tramadol and other synthetic opioids included)"
    ),
}
SETTING_GLOSS = {
    "all": "every overdose visit, OASIS's ER-Inpatient Visits: er + inpatient",
    "er": ("OASIS's ER Visits: emergency room visits that did not lead to admission"),
    "inpatient": (
        "OASIS's Inpatient Visits: hospital stays (discharges), including "
        "patients admitted through the ER, who count once"
    ),
}


def description_text() -> str:
    return (
        "Drug overdose emergency room visits and hospital stays of Georgia "
        "residents, as Georgia DPH's OASIS publishes them: any mention of a drug "
        "poisoning (ICD-10-CM T36-T50, alcohol excluded) of any intent "
        "(unintentional, self-harm, assault or undetermined), initial "
        "encounter. By setting (er: ER visits that did not lead to admission; "
        "inpatient: hospital stays, including patients admitted through the ER; "
        "all: both, which add up) and by the drugs involved (all overdoses, any "
        "opioid, heroin and, from "
        f"{FENTANYL_FROM}, fentanyl; the types overlap). Georgia and each of its "
        f"159 counties, {YEARS_TEXT}, overall, by race and ethnicity and by sex: "
        "the age-adjusted visit rate per 100,000 (key metric), the crude visit "
        "rate per 100,000, the number of visits and the population. Visits are "
        "not people or deaths: never compare or add them to drug_overdose_deaths."
    )


def opioid_sentence() -> str:
    """The opioid types' Georgia series (pinned), after the cut."""
    ao, he, fe = (OPIOID_SERIES[d] for d in ("any_opioid", "heroin", FENTANYL))
    return (
        "Georgia's opioid overdose visits (every setting): any_opioid "
        f"{ao[2016]:,} in 2016, {ao[2021]:,} in 2021 (the peak), {ao[NEWEST]:,} in "
        f"{NEWEST}; heroin {he[2016]:,}, {he[2021]:,} and {he[NEWEST]:,}; "
        f"fentanyl {fe[FENTANYL_FROM]:,} in {FENTANYL_FROM}, {fe[2023]:,} in 2023 "
        f"and {fe[NEWEST]:,} in {NEWEST}. T40.41 was new in October 2020, so part "
        f"of fentanyl's rise from {FENTANYL_FROM} to 2023 may be hospitals "
        "starting to use the code (our reading)."
    )


def ethnicity_sentence(f: dict) -> str:
    (lo_year, lo), (hi_year, hi) = f["georgia_share_min"], f["georgia_share_max"]
    worst = f["county_share_max"]
    u = f["all_unknown_ethnicity"]
    (e_year, _, e_visits), e_name = u["every_visit"][0], u["every_visit_names"][0]
    l_year, _, l_drug, _, l_visits = u["largest"]
    served = f["all_unknown_slices_served"]
    return (
        "OASIS's hospital data records ethnicity from 2016, this module's first "
        "year, but some hospitals still do not (OASIS: about 9% of discharges; "
        f"{ISSUES_URL}): {lo:.1%} ({lo_year}) to {hi:.1%} ({hi_year}) of Georgia's "
        "overdose visits a year are of unknown ethnicity (race_unknown), and up "
        f"to {worst['share']:.0%} of a county's among counties with "
        f"{MIN_COUNTY_VISITS} or more visits ({worst['county_name']}, "
        f"{worst['year']}: {worst['all']:,} visits). In smaller counts every "
        f"visit can be of unknown ethnicity ({u['slices']} county, year, drug "
        f"type and setting combinations, such as all {e_visits} of {e_name} "
        f"County's overdose visits in {e_year} and all {l_visits} of "
        f"{u['largest_name']} County's {l_drug} visits in {l_year}): there every "
        "race group shows 0 visits and, where published, a rate of 0, which "
        "means ethnicity went unrecorded, not that no one in the group had a "
        "visit. The race mask NULLs the race rows of most of them (both "
        f"examples); {served} remain, in county-years where 20% or fewer of all "
        "overdose visits lack ethnicity. So the race groups' counts and rates "
        "run low, unevenly by county and year; OASIS advises caution with "
        "Hispanic figures."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    without = f["nonzero_rows_without_rate"] / f["nonzero_rows"]
    (c_name, c_rate), (w_name, w_rate) = BORDER_2024.values()
    ga = GEORGIA_2024["all"][CRUDE]
    dade = f["dade_2024"]
    top = f["highest_crude_rate"]
    return (
        "Overdose ER visits and hospital stays in Georgia non-federal hospitals, "
        "by home county: visits, not people (repeat visits count) or deaths: "
        "never compare or add them to drug_overdose_deaths. Border counties look "
        "low: out-of-state stays are missing. setting all = er + inpatient. "
        "drug_type rows overlap: never add across them. fentanyl has no rows "
        f"before {FENTANYL_FROM} (no code until October 2020). OASIS withholds "
        "rates on 1-4 visits. Race-group rates run low: ethnicity is often "
        "unknown (NULL above 20%). "
        f"{rt.AGE_ADJUSTED_SENTENCE} {rt.SUPPRESSION_SENTENCE} "
        f"{hosp.NO_POPULATION_SENTENCE} {without:.0%} of rows with at least one "
        "visit have no age-adjusted rate, mostly 1-4 visits in small counties "
        "and groups; on race rows OASIS also withholds it where a group has no "
        "residents in some age group (-2) or more visits than residents in one "
        "(-3: a person can have several visits). The case definition is OASIS's "
        f"({DEFINITIONS_URL}): any mention of an ICD-10-CM drug poisoning code "
        "T36-T50 (any over-the-counter, prescription or illicit drug; alcohol "
        "excluded) whose intent is unintentional, self-harm, assault or "
        "undetermined (6th character 1-4), initial encounter (7th character A or "
        "missing). er counts ER visits that did not lead to admission; "
        "inpatient counts hospital stays, including patients admitted through "
        f"the ER, who count once; all is both ({f['er_share_min']:.0%} to "
        f"{f['er_share_max']:.0%} of Georgia's visits a year are er). Visits are "
        "dated by discharge and include patients discharged dead (about 1% in "
        "2017-2019, OASIS says), whose deaths may also be in "
        "drug_overdose_deaths. The drug "
        "types are the poisonings listed on the visit: any_opioid (T40.0-T40.4, "
        "T40.6) contains heroin (T40.1) and fentanyl (T40.41), and a visit "
        "involving two counts in both. fentanyl is identified only by T40.41, a "
        f"code that began {FENTANYL_CODE_START}: OASIS shows 0 fentanyl visits "
        "everywhere through 2020 (even in October-December 2020), which are not "
        f"real absences: fentanyl has no rows before {FENTANYL_FROM} (dropped, "
        "not served as zeros); fentanyl overdoses of those "
        "years are in any_opioid and all "
        "(T40.4) but cannot be told apart. drug_overdose_deaths' "
        "synthetic_opioid_other_than_methadone (T40.4: fentanyl, tramadol and "
        f"other synthetic opioids) is a different definition. {opioid_sentence()} "
        "OASIS revised its counts: every overdose for 2016-2021 on 2023-02-28 "
        "(about 100 more a year) and any_opioid for 2020-2023 on 2025-07-03 "
        "(about 995 more a year statewide, for changing ICD-10-CM codes). "
        f"{race_mask_sentence(f)} {ethnicity_sentence(f)} {RACE_DETAIL} Stays in "
        "other states' hospitals "
        "and in federal (VA and military) hospitals are not counted: Dade County, "
        "next to Chattanooga, Tennessee, had "
        f"{dade[COUNT]} overdose visits in 2024 ({dade[POPULATION]:,} residents), "
        f"and {c_name}'s and {w_name}'s crude rates were {c_rate} and {w_rate} "
        f"against Georgia's {ga:,} per 100,000 (our reading: their residents use "
        "Tennessee hospitals). A small group's rates can be very high on few "
        f"residents (the highest crude rate, {top[CRUDE]:,.0f} per 100,000: "
        f"{top[COUNT]} visits of {top[POPULATION]} {top['demographic']} residents "
        f"of {top['county_name']} County, {top['year']}; our reading: repeat "
        "visits or race recorded differently by hospitals and the Census): kept "
        "as published. "
        f"{POPULATION_SENTENCE} {NEWEST} is the newest year; OASIS marks no year "
        f"provisional. {hosp.counties_add_up_sentence()} Not served: OASIS's "
        "payer and "
        "SES-vulnerability rows (their 'rates' divide by the whole place's "
        "population; payer counts belong in a separate payer topic), and age "
        "and education breakdowns. tract_geoid is always NULL."
    )


def race_mask_sentence(f: dict) -> str:
    """Decision 11 (after the cut): the shared sentence and its figures."""
    m = f["race_mask"]
    return (
        f"{rt.UNKNOWN_RACE_SENTENCE.format(events=EVENT)} It applies to "
        f"{m['place_years']:,} county-years ({m['counties']} counties, never "
        "Georgia), measured on every overdose visit (drug_type and setting all) "
        "and applied to every drug type and setting."
    )


RACE_DETAIL = (
    "race_unknown is our calculation, all minus the seven race groups: here "
    "exactly the visits of unknown ethnicity (OASIS shows no non-Hispanic visit "
    "of unknown race), a count with no population or rate."
)
POPULATION_SENTENCE = (
    f"{POPULATION} is OASIS's own population (its population module) for the "
    f"place, year and group, the denominator of every crude rate ({COUNT} / "
    f"{POPULATION} x 100,000 reproduces each published crude rate, in every "
    "setting); the race groups' populations add to all, as do male and female."
)

USAGE = (
    "Compare counties, race groups or sexes, or follow a place over time, with "
    f"{KEY_METRIC} within one drug_type and setting: it removes differences in "
    "age mix, and never adds or averages across rows. Pin setting = 'all', "
    "drug_type = 'all' and demographic = 'all' for every overdose visit. "
    "setting adds up: er + inpatient = all. To combine places or groups, add "
    "the counts of rows that have one, within one drug_type and setting: "
    f"SUM({COUNT}) * 100000 / SUM({POPULATION}) over rows where {COUNT} is not "
    f"NULL is their crude visit rate (pooled_rates), equal to {CRUDE} on a "
    f"single row where OASIS publishes it. {hosp.RACE_POOL_SENTENCE} Never sum "
    f"{COUNT} across drug_type values (the "
    f"types overlap and nest), and never sum {POPULATION} across drug_type or "
    "setting (it repeats on every row). The share of overdose visits involving "
    "a drug is that drug_type's visits divided by drug_type = 'all' visits for "
    f"the same place, year, group and setting; fentanyl starts in {FENTANYL_FROM}. "
    "These are visits, not people or deaths: never mix them with "
    "drug_overdose_deaths. Read directly with DuckDB over Parquet."
)


def column_specs(codes: dict[str, dict[str, int]], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    drug_values = "; ".join(f"{c} ({DRUG_GLOSS[c]})" for c in DRUGS.valid_values)
    setting_values = "; ".join(f"{s} ({SETTING_GLOSS[s]})" for s in SETTINGS)
    top = f["highest_key_metric"]
    masked = f["no_population_masked"]
    race = " " + hosp.race_mask_null_meaning(f["race_mask"], EVENT)
    ga = GEORGIA_2024["all"]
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
            "example": FULTON,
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
                "The group: all; race groups hispanic (any race) and "
                "non-Hispanic white, black, asian, native_american (American "
                "Indian or Alaska Native), pacific_islander (Native Hawaiian or "
                "Other Pacific Islander) and multiracial, plus race_unknown "
                "(our calculation: all minus those seven; here exactly the "
                "visits of unknown ethnicity); gender male and female. Every "
                f"year. {hosp.RACE_ADD_UP_CLAUSE}, and so do male and female. "
                "Where race or ethnicity is unknown for more than 20% of a "
                "county-year's overdose visits, the race groups' counts and rates "
                "are NULL (limitations)."
            ),
        },
        {
            "name": DRUG,
            "type": "string",
            "nullable": False,
            "example": "all",
            "validValues": DRUGS.valid_values,
            "short_description": "Drug involved in the overdose visit",
            "description": (
                "Which overdose visits the row counts, by the drugs involved "
                f"(ICD-10-CM codes as OASIS defines them): {drug_values}. The "
                "types overlap: a visit involving several drugs counts under "
                "each, and they nest: any_opioid is within all; heroin and "
                "fentanyl are within any_opioid. Never sum across drug_type. "
                f"Definitions: {DEFINITIONS_URL}."
            ),
        },
        {
            "name": SETTING,
            "type": "string",
            "nullable": False,
            "example": "all",
            "validValues": list(SETTINGS),
            "short_description": "Where the overdose was treated (ER or hospital stay)",
            "description": (
                f"Where the visit was treated: {setting_values}. er and "
                "inpatient never overlap: their visits add up to all's in every "
                f"place, year, group and drug type; {POPULATION} repeats on every "
                "setting row."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "short_description": (
                "Overdose visits per 100,000 residents, adjusted for age"
            ),
            "null_meaning": rt.rate_null_meaning(
                codes[KEY_METRIC],
                adjusted=True,
                residual=None,
                event=EVENT,
                no_population=masked[KEY_METRIC],
            )
            + race,
            "description": (
                "OASIS's age-adjusted drug overdose visit rate per 100,000 "
                "residents of the place and group, in the setting (weighted by "
                "the year 2000 U.S. standard million): the fair comparison "
                "across places, groups and years with different age mixes. Never "
                "add or average it across rows. 0 where the group had no such "
                "visits; NULL where OASIS withholds it (null_meaning). Georgia "
                f"2024, every overdose visit: {ga[KEY_METRIC]}. The highest, "
                f"{top[KEY_METRIC]:,.1f} (drug_type {top[DRUG]}, setting "
                f"{top[SETTING]}, {top['demographic']}, {top['county_name']} County "
                f"({top['county_fips']}), {top['year']}: {top[COUNT]} visits, "
                f"{top[POPULATION]} residents), is preserved as published: a "
                "small group's rate on few residents."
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
            + race,
            "description": (
                "OASIS's crude drug overdose visit rate: visits per 100,000 "
                f"residents of the place and group ({COUNT} / {POPULATION} x "
                f"100,000). Combine places or groups as SUM({COUNT}) * 100000 / "
                f"SUM({POPULATION}) over rows with a count, within one drug_type "
                "and setting (a race group pooled over counties leaves out the "
                "county-years the race mask NULLs, so it is not Georgia's). 0 "
                "where the group had no such visits; NULL where it has no "
                "residents in "
                f"the place ({POPULATION} 0). Georgia 2024, every overdose "
                f"visit: {ga[CRUDE]}. A person can have several visits, so a "
                "small group's rate can be very high."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "null_meaning": race.strip(),
            "description": (
                "Drug overdose visits of residents of the place and group in the "
                "setting involving the drug type (drug_type = 'all': every "
                "overdose visit): visits, not people. OASIS publishes every "
                "count, however small; NULL only by the race mask. The types "
                "overlap, so never sum across "
                "drug_type; er + inpatient = all. race_unknown is our subtraction "
                f"from OASIS's counts. Georgia 2024, every overdose visit: "
                f"{ga[COUNT]:,} ({GEORGIA_2024['er'][COUNT]:,} er, "
                f"{GEORGIA_2024['inpatient'][COUNT]:,} inpatient)."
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
                "every drug_type and setting row of a place and group, so never "
                "sum it across them. 0 for a group with no residents in the "
                "place, whose rates are then NULL."
            ),
        },
    ]


# =============================================================================
# 6. Quality checks (§15b)
# =============================================================================


def subset_checks() -> list[dict]:
    """In every place, year, group and setting each drug type's visits never
    exceed its parent's (``_overdose.subset_checks`` with ``setting`` in the
    grain and fentanyl's rows absent before 2021); the race mask's NULL rows
    are left out."""
    checks = od.subset_checks(
        DRUGS,
        COUNT,
        "visits",
        extra_grain=(SETTING,),
        absent={FENTANYL: f"year < {FENTANYL_FROM}"},
        note=f"fentanyl has no rows before {FENTANYL_FROM}.",
    )
    return [hosp.skip_null_rows(c, COUNT) for c in checks]


def _setting_sum_check() -> dict:
    return {
        "name": "setting_all_is_er_plus_inpatient",
        "description": (
            "Every overdose visit is an ER visit not admitted (er) or a hospital "
            "stay (inpatient), once: all = er + inpatient in every place, year, "
            "group and drug type (rows the race mask NULLs left out)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, "
            f"{DRUG}, SUM(CASE WHEN {SETTING} = 'all' THEN {COUNT} END) AS total, "
            f"SUM(CASE WHEN {SETTING} = 'er' THEN {COUNT} END) AS er, "
            f"SUM(CASE WHEN {SETTING} = 'inpatient' THEN {COUNT} END) AS ip "
            f"FROM {{object}} WHERE {COUNT} IS NOT NULL "
            f"GROUP BY year, county_fips, demographic, {DRUG}) "
            "WHERE total IS NULL OR er IS NULL OR ip IS NULL OR total <> er + ip"
        ),
        "mustBe": 0,
    }


def quality_checks() -> list[dict]:
    known = list(rt.KNOWN_RACE_GROUPS)
    rates = f"({CRUDE} IS NOT NULL OR {KEY_METRIC} IS NOT NULL)"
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
                "A group with no visits has rates of 0 where published; where "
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
            "name": "population_same_on_every_drug_type_and_setting",
            "description": (
                f"{POPULATION} is the place and group's, the same on every "
                "drug_type and setting."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, "
                f"COUNT(DISTINCT {POPULATION}) AS n FROM {{object}} "
                "GROUP BY year, county_fips, demographic) WHERE n > 1"
            ),
            "mustBe": 0,
        },
        _setting_sum_check(),
        hosp.dropped_rows_check(
            GOLD_DROP,
            f"no_fentanyl_rows_before_{FENTANYL_FROM}",
            (
                f"fentanyl has no rows before {FENTANYL_FROM}: OASIS identifies it "
                f"only by ICD-10-CM T40.41, a code that began {FENTANYL_CODE_START}."
            ),
        ),
        *subset_checks(),
        hosp.partition_check(
            "race_groups_add_to_all",
            [*known, rt.RACE_UNKNOWN],
            "The seven race groups plus race_unknown add up to all (county-years "
            "the race mask NULLs left out).",
            COUNT,
            count_col=COUNT,
            grain=(DRUG, SETTING),
            skip_null=True,
        ),
        hosp.partition_check(
            "sexes_add_to_all",
            list(rt.SEX_GROUPS),
            "male + female = all (OASIS has no unknown sex).",
            COUNT,
            count_col=COUNT,
            grain=(DRUG, SETTING),
        ),
        hosp.partition_check(
            "race_group_populations_add_to_all",
            known,
            "The seven race groups' populations add up to all's.",
            POPULATION,
            count_col=COUNT,
            grain=(DRUG, SETTING),
        ),
        hosp.partition_check(
            "sex_populations_add_to_all",
            list(rt.SEX_GROUPS),
            "male + female populations = all's.",
            POPULATION,
            count_col=COUNT,
            grain=(DRUG, SETTING),
        ),
        hosp.counties_add_check(
            "counties_add_to_georgia",
            "County visits add up to Georgia's row (a race group with a masked "
            "county is left out: the two race-group checks below test it).",
            COUNT,
            grain=(DRUG, SETTING),
            skip_null=True,
        ),
        *hosp.race_county_checks(COUNT, EVENT, grain=(DRUG, SETTING)),
        hosp.counties_add_check(
            "county_populations_add_to_georgia",
            (
                "County populations add up to Georgia's for every group but "
                "race_unknown (the race mask keeps them), so the pooled crude "
                "rate of all counties is Georgia's for all, male and female."
            ),
            POPULATION,
            grain=(DRUG, SETTING),
            where="demographic <> 'race_unknown'",
        ),
        hosp.full_grid_check(
            ROWS_BY_YEAR,
            (
                f"Every year has {NUM_PLACES} places x {len(rt.DEMOGRAPHICS)} "
                f"groups x {len(DRUGS.codes)} drug types x {len(SETTINGS)} "
                f"settings, less fentanyl before {FENTANYL_FROM}."
            ),
        ),
        *hosp.race_mask_checks(
            COUNT,
            [KEY_METRIC, CRUDE, COUNT],
            [COUNT],
            total_where=f"{DRUG} = 'all' AND {SETTING} = 'all'",
        ),
        {
            "name": "tract_geoid_always_null",
            "description": "State and county rows only.",
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": f"year_from_{EXPECTED_YEARS[0]}",
            "description": f"The module starts in {EXPECTED_YEARS[0]}.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE year < {EXPECTED_YEARS[0]}"
            ),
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
            f"{rt.SOURCE}, Drug Overdose ER and Inpatient Visits; "
            f"{rt.POPULATION_SOURCE}"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations_text(f),
        usage=USAGE,
        quality_checks=quality_checks(),
        # OASIS withholds rates (never counts): a NULL rate is withheld or
        # not computable, and a NULL count is our race mask (fentanyl before
        # 2021 has no rows); a 0 count is a real zero.
        suppressed_to_null=True,
        zero_is_real=True,
        pooled_min_count=rt.pooled_min_count("visits"),
        non_additive=[
            {
                "column": DRUG,
                "reason": (
                    "The drug types overlap and nest: a visit involving several "
                    "drugs counts under each, all contains every overdose visit "
                    "and any_opioid every opioid one, so visits summed across "
                    f"drug types count the same visits more than once; "
                    f"{POPULATION} is the place and group's whole population, "
                    "repeated on every drug_type row."
                ),
            },
            {
                "column": SETTING,
                "reason": (
                    f"{POPULATION} is the place and group's whole population, "
                    "repeated on every setting row as the denominator of that "
                    "row's rate, so a sum across settings counts the same "
                    "residents again (visits do add up: er + inpatient = all)."
                ),
                "metrics": [POPULATION],
            },
        ],
        pooled_rates=[{"column": CRUDE, "numerator": COUNT, "denominator": POPULATION}],
        search_aliases={
            "en": [
                "overdose ER visits",
                "opioid ER visits",
                "fentanyl overdose visits",
                "nonfatal overdoses",
                "overdose hospitalizations",
                "overdose emergency room",
                "ER visits for drugs",
                "heroin overdose hospital",
                "opioid overdose stays",
            ],
            "es": [
                "sobredosis en emergencias",
                "urgencias por sobredosis",
                "visitas por opioides",
                "hospitalizaciones por sobredosis",
                "sobredosis no fatales",
                "sobredosis de fentanilo",
                "sobredosis de heroína",
                "urgencias por drogas",
                "sobredosis en hospitales",
            ],
        },
    )


# =============================================================================
# 7. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    years = rt.check_bronze_years(RATE_TOPICS["all"], EXPECTED_YEARS)
    combined, codes = build_gold(manifest, years)
    # §4b masks: the helper's no-population mask ran per setting in its
    # build_year (on the manifest; re-recorded for the rows kept after the
    # fentanyl drop). The race mask (decision 11) follows the pins and the
    # no-population proof, which read the published counts.
    f = facts(combined, manifest)
    combined, f["race_mask"] = mask_race(combined, manifest)
    f |= served_facts(combined)
    manifest.add_note("prose_facts", f)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "demographic", DRUG, SETTING])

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

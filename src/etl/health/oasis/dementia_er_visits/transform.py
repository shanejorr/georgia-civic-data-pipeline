"""Transform OASIS ADRD emergency room visits into dementia_er_visits.

Emergency room visits of Georgia residents whose principal diagnosis is
Alzheimer's disease or a related dementia, in OASIS's ADRD cause list
(nested): the all-ADRD total, 8 cause groups and the subtypes listed in three
of them, for Georgia and its 159 counties, 2016-2024: OASIS's age-adjusted ER
visit rate per 100,000 (key metric), its crude ER visit rate per 100,000, the
number of ER visits and OASIS's population, overall, by race and ethnicity
(platform race groups) and by sex.

Bronze: the shared directories ``data/bronze/health/oasis/dtt_eradrd`` (the
ADRD ER module's GetData responses, ``adrdcauses`` batches of the ``none``,
``race-eth`` (two batches) and ``sex`` requests; 4 responses a year read) and
``data/bronze/health/oasis/dtt_population`` (the Population module, for
``num_population``), both in this topic's ``bronze:`` field. The OASIS
rate-topic helper ``_rate_topic.py`` does the reading, decoding, race
mapping, summary-row cross-checks, cell codes, population join and
no-population mask; ``_hospital.py`` gives the ER measures and the year loop
that tallies the all-ADRD age-adjusted rate's codes; ``_adrd.py`` gives the
ADRD cause tree (shared with dementia_deaths and the discharge sibling). This
file supplies the read list, the hold-back, pins, facts, prose and checks.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC, family "dementia (ADRD) ER visit"): ER visits, the crude ER
visit rate and the age-adjusted ER visit rate measure the same event; the
population is the crude rate's denominator. The page offers no other measure
(``config/data/measureERADRD.json``). SES rows stay in bronze (decided
2026-10-27); payer rows stay in bronze too (no payer topic is entered for
this module).

Key metric (§4c): ``age_adjusted_er_visit_rate_per_100k``
(``rate_per_population``), with **no ``metric_component``** (decided by Shane
2026-10-27, the precedent for every age-adjusted rate). ``pooled_rates``
declares ``er_visit_rate_per_100k`` = ``num_er_visits`` / ``num_population``
(x 100,000), which ``_rate_topic.check_crude_rate`` proves on every
published crude rate.

Decisions (the run report lists each as made here):

1. **Years 2016-2024; 2025 held back** (decided by Shane 2026-10-27; docs
   B7). The module starts in 2016. Georgia's dementia ER visits fall from
   4,141 (2024) to 3,070 (2025), mostly unspecified_dementia (2,750 to
   1,541), while all-cause ER visits rose (``dtt_er``: 4,030,949 to
   4,066,803, checked 2026-10-28). 2025 stays in bronze until a later OASIS
   release or DPH explains the drop. Bronze must still hold exactly
   2016-2025 (``BRONZE_YEARS``); 2025's responses are decoded (so a re-pull
   that changes them stops the run on the pinned drop) and recorded on the
   manifest as read and filtered (``HELD_BACK_REASON``, note
   ``years_held_back``), never built.
2. **What counts: the principal diagnosis, and ER visits that did not end in
   admission.** The module page says "Causes are based on the principal
   diagnosis, except in cases involving an injury"
   (``config/js/wq.page.eradrd.js``). Its definitions page
   (https://oasis.state.ga.us/dtt/content/DefADRDER.html) calls it the
   "underlying cause of illness", wording borrowed from death data; the data
   settle it: alzheimers_disease (G30) equals the Alzheimer's Disease visits
   of OASIS's all-cause ER module (``dtt_er``, principal diagnosis, in its
   Detailed, NCHS and Georgia rankable lists) in all 160 places and every
   year 2016-2025, counts and Georgia's age-adjusted rates (checked
   2026-10-28), and parkinsons_disease_only (G20) runs 3-10 Georgia visits a
   year below the ER module's Parkinson's (G20-G21). A visit with dementia as
   a secondary diagnosis only is not counted. The same definitions page
   says ER visits exclude "those admitted as an inpatient to a hospital (ER
   data and Discharge data are mutually exclusive)": ADRD visits that end in
   admission are discharges. These visits are a subset of
   ``er_visits_by_cause``'s, so the two are never added.
3. **The cause list, nested, all 25 causes served.** The page's tree is
   ``_adrd.TREE`` exactly (``_adrd.check_page_cause_tree``). OASIS's
   definitions page gives this module's ICD-10-CM codes, so the glosses here
   follow it, overriding ``_adrd.ICD10`` where it differs (CJD is the whole
   A81 category; the dementia-in-other-diseases subtypes are F02 codes only;
   G31.83 and G31.85 are "contained within G31.8"). Every cause has at least
   one visit in 2016-2024, so none is dropped (``UNUSED_CAUSES`` is empty;
   the run stops if a cause ever has no visit). The three F02 subcodes
   ICD-10-CM added on 2022-10-01 (dementia_with_anxiety,
   dementia_with_mood_disturbance, dementia_with_psychotic_disturbance) have
   no rows before 2022 (Shane, 2026-10-29, decision 1: drop a row when no
   value can exist; ``_adrd.f02_drop_rules``, ``_hospital.build_gold`` proves
   each dropped row is 0 and records it as filtered); 2022 stays, covering
   October-December only (caveated).
4. **How the causes add up** (measured in every place, year and group): the
   8 groups add up to ``all`` exactly; the Alzheimer's subtypes and the
   dementia-in-other-diseases subtypes add up to their group exactly; within
   other_degenerative_nervous_system_diseases (G31), lewy bodies (G31.83) and
   corticobasal degeneration (G31.85) are inside
   other_specified_degenerative_nervous_system_diseases (G31.8), so the
   group's seven listed subtypes exceed it on some rows, while its five
   direct subtypes never do (1-5 visits short on 56 rows, probably Pick's
   disease, G31.01, which is not listed: our reading). The bronze report's
   "13 top-level causes differ from All ADRD Causes" counted
   dementia_in_other_diseases's five subtypes beside it (2024: 4,238 -
   4,141 = 97, its visits). ``cause`` is ``non_additive``; the contract checks
   each identity that holds (``HIERARCHY``).
5. **OASIS's ``Selected Causes Total`` exists in this module** (895 for
   Georgia in 2024, not the 4,141 total): the sum of the selected listed
   causes with G31.83 and G31.85 left out, i.e. each visit once. To check it
   on every response with the helper's nested rule (``Selected Causes Total``
   = the sum of the listed causes), the list the helper *reads* with moves
   those two out of G31's listed causes into entries of their own
   (``read_cause_list``, new here: a candidate for ``_adrd.cause_list``).
   The served hierarchy is the page's.
6. **Race groups from 2016, ethnicity recorded every year.** The module
   starts in 2016, the first year OASIS's hospital data record ethnicity, so
   every year reads the race x ethnicity responses (``_hospital.build_gold``
   with ``race_from`` 2016, i.e. ``rt.build_year`` every year). Unknown
   ethnicity counts only in ``race_unknown``: 13.6% of Georgia's visits in
   2016, under 1% in 2023-2024, up to 92% of a county's (Hall, 2016). Kept as
   OASIS publishes them and caveated; ``facts`` stops if Georgia's unknown
   share ever reaches ``UNKNOWN_SHARE_MAX``. Where it is more than 20% of a
   county-year's visits, the race groups are masked (decision 12).
7. **Withheld rates.** On cause = 'all', OASIS publishes the age-adjusted
   rate for Georgia's all, male and female rows every year (only
   native_american and pacific_islander, on 1-4 visits, lack it in some
   years), and withholds it for the 29-43 counties a year with 1-4 visits
   (-5); the all and sex rows carry no other code (no -3, unlike the
   discharge and ER modules' All Causes). ``_hospital.withheld_total_facts``
   expects -3 on those rows and so does not fit: ``withheld_facts`` here
   checks and summarizes the manifest's ``total_cause_adjusted_codes``
   instead (a candidate for the helper). The key metric's ``null_meaning`` is
   ``rt.rate_null_meaning`` (codes -5, -3, -2).
8. **No-population mask** (helper decision 7): OASIS codes the age-adjusted
   rate -2 on rows with no residents, so the mask NULLs only the crude rate
   (0 shown by OASIS); checked against the manifest.
9. **Demographics and cell codes** as in the other OASIS rate topics:
   ``race_unknown`` = all minus the seven race groups (visits only); OASIS
   never suppresses a visit count (``rt.finish_year`` stops otherwise).
10. **Pinned figures**: every number the prose quotes is pinned (``PINS``,
    ``HELD_BACK_PINS``) or computed from gold and checked (``facts``).
11. **Review fixes (data-review-claude, 2026-10-28), all prose and pins:**
    - Georgia's vascular_dementia visits halve in 2023 (110 to 51; 62 in
      2024) while dementia_in_other_diseases and unspecified_dementia rise,
      after ICD-10-CM expanded its dementia codes in October 2022 (our
      reading: coding, not a real fall). The dementia discharge topic shows
      the same break; dementia deaths (ICD-10) do not. Pinned and caveated
      (``VASCULAR``, ``F02_VISITS``, ``UNSPECIFIED_VISITS``).
    - Houston County's dementia ER visits are coded non-Hispanic
      multiracial in 2017 only (34 of 56; 0 in 2016 and 2018), the same
      one-year coding as its all-cause ER visits (``er_visits_by_cause``), so
      Georgia's 2017 multiracial figures are inflated (103 visits against 53
      and 32). Pinned and caveated (``HOUSTON_PINS``,
      ``GEORGIA_MULTIRACIAL``); ``facts`` computes Houston's share.
    - OASIS codes the age-adjusted rate -3 ("numerator greater than
      denominator") on 41 rows, 29 of them with no visits, where the helper's
      wording (a count above an age group's population) cannot hold. New
      here: ``adjusted_minus3_by_visits`` re-reads the race x ethnicity
      responses for the codes by visits (the helper's ``CodeTally`` keeps
      codes per column, not per row) and the key metric's ``null_meaning``
      and description are reworded locally (``adjusted_null_meaning``).

12. **Race rows where race or ethnicity is mostly unknown** (Shane,
    2026-10-29, decision 3): in a county-year whose race_unknown share of
    all ADRD visits is above 20%, every known race group's count and both
    rates are NULL, on every cause (``_hospital.mask_unknown_race``; manifest
    note ``unknown_race_masked_place_years``). The row, its population and
    the all, sex and race_unknown rows stay; Georgia is never masked. The
    pins are checked before the mask (they quote OASIS); the sums leave the
    masked rows out, and two checks hold the mask both ways.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read; each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is exactly rows x
measures (so there is no read loss to record). Rows per response are on the
manifest (``files_processed``), and every decoded row not carried to gold is
recorded as filtered with its reason.

Memory: one response is decoded at a time and each year is finished before
the next is read; gold (364,320 rows) is exported a year at a time.

Dedup tie-break: a documented no-op. Each (year, place, group, cause) is
built once; ``sort_col`` = ``num_er_visits`` would keep the published count
if a key ever repeated, and the collision guard runs first (``rt.finish_year``).

§4b masks: the helper's no-population mask and the race mask (decision
12). Counts are whole and >= 0 and the crude rate is exactly visits /
population x 100,000 wherever published. Extreme-but-conceivable values
(small race groups' rates on a population of under 100) are preserved as
published (manifest note
``prose_facts``).

Quality checks authored (§15b): crude rate = visits / population x 100,000;
rates NULL on 1-4 visits; crude rate published on 5+ visits with residents,
and the age-adjusted rate on the all, male and female rows with 5+ visits;
zero visits -> rates 0 where published; no rate where the population is 0;
race_unknown has no population or rate; population present and the same on
every cause; the 8 groups add up to all; the Alzheimer's and
dementia-in-other-diseases subtypes add up; G31's direct subtypes and G31.8's
contained subtypes never exceed their parent; the three October-2022 F02
codes have no row before 2022; race groups, sexes and their populations add
to all; counties add to Georgia (a race group with a masked county is
bounded, and the seven summed exactly, instead); the full grid of each year;
the race mask both ways; tract_geoid NULL; years 2016-2024. The sums leave out the rows
the race mask NULLs.

Usage:
    uv run python -m src.etl.health.oasis.dementia_er_visits.transform
"""

from __future__ import annotations

import gc
import logging
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _adrd as adrd
from src.etl.health.oasis import _hospital as hosp
from src.etl.health.oasis import _rate_topic as rt
from src.utils.crosswalks import load_counties_dimension
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "dementia_er_visits"
MODULE = "eradrd"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_eradrd"
GOLD_DIR = Path("data/gold/health/dementia_er_visits")

# Decision 1: bronze holds 2016-2025 (a new year stops the run until the
# prose is updated); 2025 is held back (Shane, 2026-10-27).
BRONZE_YEARS = tuple(range(2016, 2026))
HELD_BACK_YEARS = (2025,)
PUBLISHED_YEARS = tuple(y for y in BRONZE_YEARS if y not in HELD_BACK_YEARS)
FIRST_YEAR, LAST_YEAR = PUBLISHED_YEARS[0], PUBLISHED_YEARS[-1]
YEARS_TEXT = f"{FIRST_YEAR}-{LAST_YEAR}"
HELD_BACK_REASON = (
    "year_held_back (decided by Shane 2026-10-27, docs B7): Georgia's ADRD ER "
    "visits drop from 4,141 (2024) to 3,070 (2025), mostly unspecified "
    "dementia, while all-cause ER visits rose; 2025 stays in bronze until a "
    "later OASIS release or DPH explains the drop"
)

MEASURES = hosp.ER_MEASURES
KEY_METRIC = MEASURES.adjusted_col
CRUDE = MEASURES.crude_col
COUNT = MEASURES.count_col
POPULATION = rt.POPULATION_COL
EVENT = "visits"  # the plural noun the shared prose uses

# =============================================================================
# 2. The ADRD cause list
# =============================================================================

# OASIS's definitions page (DefADRDER.html): these two are "contained within
# G31.8", other_specified_degenerative_nervous_system_diseases (decision 4).
G31_8 = "other_specified_degenerative_nervous_system_diseases"
CONTAINED_IN_G31_8 = (
    "neurocognitive_disorder_with_lewy_bodies",
    "corticobasal_degeneration",
)
# Decision 3: causes with no visit anywhere, 2016-2024 (the run stops unless
# this is exactly the set of causes with no visit).
UNUSED_CAUSES: tuple[str, ...] = ()


def read_cause_list() -> rt.CauseList:
    """The list the helper reads with (decision 5): ``_adrd.TREE`` with the
    causes contained in G31.8 moved out of G31's listed causes into entries
    of their own, right after G31. OASIS's ``Selected Causes Total`` counts
    each visit once, so it is the sum of the listed causes without them; the
    helper's nested rule then checks it on every response.

    New here (not in ``_adrd``): a candidate for ``_adrd.cause_list`` (an
    option naming causes contained in another listed cause).
    """
    tree: dict[str, list[tuple[str, str]]] = {}
    for group, members in adrd.TREE.items():
        tree[group] = [(lab, c) for lab, c in members if c not in CONTAINED_IN_G31_8]
        for label, code in members:
            if code in CONTAINED_IN_G31_8:
                tree[label] = [(label, code)]
    return rt.CauseList.nested(adrd.SOURCE, adrd.SLUG, adrd.TOTAL_LABEL, tree)


READ_CAUSES = read_cause_list()
SERVED_CAUSES = adrd.cause_list(UNUSED_CAUSES)  # the page's hierarchy
GROUPS: dict[str, list[str]] = {g: list(c) for g, c in SERVED_CAUSES.groups.items()}
NUM_GROUPS = len(GROUPS)  # 8
NUM_CAUSES = len(SERVED_CAUSES.codes)  # 25, all included
OTHER_DEGENERATIVE = "other_degenerative_nervous_system_diseases"
ALZHEIMERS = "alzheimers_disease"
F02 = "dementia_in_other_diseases"
RATE_TOPIC = rt.RateTopic(
    module=MODULE,
    bronze_dir=BRONZE_DIR,
    measures=MEASURES,
    causes=READ_CAUSES,
    first_year=FIRST_YEAR,
)

# Decision 4: parent -> (listed causes, exact?), the identities the data
# shows in every place, year and group; checked in facts and the contract.
HIERARCHY: dict[str, tuple[tuple[str, ...], bool]] = {
    ALZHEIMERS: (tuple(GROUPS[ALZHEIMERS]), True),
    F02: (tuple(GROUPS[F02]), True),
    OTHER_DEGENERATIVE: (
        tuple(c for c in GROUPS[OTHER_DEGENERATIVE] if c not in CONTAINED_IN_G31_8),
        False,
    ),
    G31_8: (CONTAINED_IN_G31_8, False),
}

# F02 subtypes whose codes ICD-10-CM added in October 2022 (F02.82-F02.84 and
# the severity codes): no rows before 2022 (decision 3; _adrd pins them).
F02_CODES_FROM_2022 = adrd.F02_OCTOBER_2022
F02_NEW_FROM = adrd.F02_RECORDED_FROM
DROP = adrd.f02_drop_rules(PUBLISHED_YEARS)

# =============================================================================
# 3. Gold schema and pins
# =============================================================================

METRIC_COLUMNS = RATE_TOPIC.metric_columns  # key metric, crude, count, population
STANDARD_COLUMNS = RATE_TOPIC.standard_columns
TARGET_TYPES = RATE_TOPIC.target_types
NATURAL_KEYS = RATE_TOPIC.natural_keys
NUM_PLACES = 160  # Georgia + 159 counties
ROWS_BY_YEAR = {
    y: NUM_PLACES
    * len(rt.DEMOGRAPHICS)
    * (NUM_CAUSES - sum(r.applies(y) for r in DROP))
    for y in PUBLISHED_YEARS
}

FULTON, COBB = "13121", "13067"
GEORGIA_2016 = {COUNT: 3_463, CRUDE: 33.6, KEY_METRIC: 36.1}
GEORGIA_2024 = {COUNT: 4_141, CRUDE: 37.0, KEY_METRIC: 31.7}
UNSPECIFIED = "unspecified_dementia"
UNSPECIFIED_2024 = 2_750
# Decision 1: Georgia's 2025 figures (bronze only), quoted in limitations.
HELD_BACK_PINS = {"all": 3_070, UNSPECIFIED: 1_541}
# Decision 5: Georgia's Selected Causes Total in 2024 (not served).
SELECTED_CAUSES_TOTAL_2024 = 895
# Decision 6: Georgia's race_unknown visits in the first and last year.
RACE_UNKNOWN_VISITS = {2016: 471, 2024: 34}
UNKNOWN_SHARE_MAX = 0.25  # Georgia's unknown share stays below it every year
UNKNOWN_SHARE_MIN_VISITS = 50  # counties quoted for their unknown share
# Decision 11 (review fix): Georgia's visits around the October 2022
# ICD-10-CM dementia code expansion, quoted in limitations.
VASCULAR = {2022: 110, 2023: 51, 2024: 62}
F02_VISITS = {2022: 66, 2023: 103}
UNSPECIFIED_VISITS = {2022: 2_516, 2023: 2_734}
# Decision 11 (review fix): Houston County's one-year multiracial coding
# (all ADRD causes) and Georgia's multiracial visits and age-adjusted rates
# around it, quoted in limitations.
HOUSTON = "13153"
HOUSTON_MULTIRACIAL = {2016: 0, 2017: 34, 2018: 0}
# Houston's county-years the race mask NULLs among those (its 2016 race rows):
# the prose says the served rows are NULL there (checked on served gold).
HOUSTON_MASKED_YEARS = (2016,)
HOUSTON_ALL_2017 = 56
HOUSTON_MULTIRACIAL_2017_RATE = 2_452.6
GEORGIA_MULTIRACIAL = {2016: (53, 45.5), 2017: (103, 85.4), 2018: (32, 25.5)}


def _county_pin(fips: str, year: int, **values) -> dict:
    return {
        "county_fips": fips,
        "year": year,
        "demographic": "all",
        "cause": "all",
    } | values


# Probe values and every figure the prose quotes: a re-pull that moves one
# stops the run. Rates compare at OASIS's 0.1.
PINS = [
    rt.state_pin(2016, "all", **GEORGIA_2016),
    rt.state_pin(2024, "all", **GEORGIA_2024),
    rt.state_pin(2024, "all", UNSPECIFIED, **{COUNT: UNSPECIFIED_2024}),
    rt.state_pin(2024, "all", ALZHEIMERS, **{COUNT: 637}),
    rt.state_pin(2024, "all", F02, **{COUNT: 97}),
    _county_pin(FULTON, 2024, **{COUNT: 337, KEY_METRIC: 30.4}),
    _county_pin(COBB, 2024, **{COUNT: 246}),
    *(
        rt.state_pin(y, rt.RACE_UNKNOWN, **{COUNT: n})
        for y, n in RACE_UNKNOWN_VISITS.items()
    ),
    *(
        rt.state_pin(y, "all", cause, **{COUNT: n})
        for cause, by_year in (
            ("vascular_dementia", VASCULAR),
            (F02, F02_VISITS),
            (UNSPECIFIED, UNSPECIFIED_VISITS),
        )
        for y, n in by_year.items()
    ),
    *(
        rt.state_pin(y, "multiracial", **{COUNT: n, KEY_METRIC: r})
        for y, (n, r) in GEORGIA_MULTIRACIAL.items()
    ),
    _county_pin(HOUSTON, 2017, **{COUNT: HOUSTON_ALL_2017}),
]
# Houston's multiracial rows (all ADRD causes), pinned beside PINS.
HOUSTON_PINS = [
    {
        "county_fips": HOUSTON,
        "year": y,
        "demographic": "multiracial",
        "cause": "all",
        COUNT: n,
        **({KEY_METRIC: HOUSTON_MULTIRACIAL_2017_RATE} if n else {}),
    }
    for y, n in HOUSTON_MULTIRACIAL.items()
]

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def build_gold(manifest: TransformManifest) -> tuple[pl.DataFrame, dict]:
    """The page's tree checked, the held-back year recorded, then every
    published year read and finished one at a time (``_hospital.build_gold``,
    race groups every year). Returns gold and the code totals."""
    manifest.add_note(
        "cause_hierarchy_oasis_labels",
        adrd.check_page_cause_tree(BRONZE_DIR, MODULE),
    )
    manifest.add_note("cause_groups_served", GROUPS)
    manifest.add_note(
        "cause_nesting_checked",
        {p: {"listed": list(c), "exact": e} for p, (c, e) in HIERARCHY.items()},
    )
    # Decision 5: what the helper's nested summary check sums with this list.
    manifest.add_note(
        "selected_causes_total_rule",
        {
            "rule": (
                "OASIS's Selected Causes Total = the sum of the selected listed "
                "causes without those contained in G31.8 (each visit once); "
                "checked on every response by rt.check_summary_rows"
            ),
            "listed_causes_summed": list(READ_CAUSES.listed_codes),
            "left_out_contained_in_g31_8": list(CONTAINED_IN_G31_8),
            "georgia_2024": SELECTED_CAUSES_TOTAL_2024,
        },
    )
    if (NUM_GROUPS, NUM_CAUSES) != (8, 25):
        raise ValueError(f"{NUM_GROUPS} groups / {NUM_CAUSES} causes, not 8 / 25")
    rt.check_bronze_years(RATE_TOPIC, BRONZE_YEARS)
    record_held_back(manifest)
    gold, codes = hosp.build_gold(
        RATE_TOPIC, PUBLISHED_YEARS, manifest, race_from=FIRST_YEAR, drop=DROP
    )
    # No year precedes FIRST_YEAR, so the helper read every race x ethnicity
    # response: drop its empty "not read" note rather than serve its reason.
    note = manifest.notes.pop(hosp.ETHNICITY_NOTE)
    if note["race_eth_responses_by_year"]:
        raise ValueError(f"race x ethnicity responses skipped: {note}")
    return gold, codes


def record_held_back(manifest: TransformManifest) -> None:
    """Decision 1: decode each held-back year's responses the topic would
    read (summary rows cross-checked as for a built year), record them as
    read and filtered, and stop unless Georgia's figures are the pinned drop.
    Never built into gold."""
    rules = rt.page_rules(BRONZE_DIR, MODULE)
    checks: dict[str, int] = {}
    held: dict[str, dict] = {}
    for year in HELD_BACK_YEARS:
        rows = 0
        files = []
        georgia: dict[str, float] = {}
        for breakdown in rt.BREAKDOWNS:
            for path in rt.response_files(
                BRONZE_DIR, MODULE, year, breakdown, READ_CAUSES.slug
            ):
                frame, _ = rt.decode_file(
                    path, rules, MEASURES.columns, year=year, fill_dims=["Cause"]
                )
                rt.check_summary_rows(frame, RATE_TOPIC, path.name, checks)
                manifest.record_file(
                    Path(f"{year}/{path.name}"),
                    year,
                    breakdown,
                    frame.height,
                    list(MEASURES.columns),
                )
                rows += frame.height
                files.append(path.name)
                if breakdown == "none":
                    georgia = dict(
                        frame.filter(
                            (pl.col(rt.GEO) == rt.STATE)
                            & pl.col("Cause").is_in(
                                [adrd.TOTAL_LABEL, "Unspecified Dementia"]
                            )
                        )
                        .select("Cause", COUNT)
                        .iter_rows()
                    )
                del frame
        got = {
            "all": int(georgia[adrd.TOTAL_LABEL]),
            UNSPECIFIED: int(georgia["Unspecified Dementia"]),
        }
        if got != HELD_BACK_PINS:
            raise ValueError(
                f"{year} Georgia visits {got} != pinned {HELD_BACK_PINS}: OASIS "
                "re-released the held-back year; revisit the hold-back and prose."
            )
        manifest.record_bronze(year, rows)
        manifest.record_filtered(year, rows, HELD_BACK_REASON)
        held[str(year)] = {
            "decoded_rows": rows,
            "files": files,
            "georgia_visits": got,
        }
    manifest.add_note(
        "years_held_back",
        {"reason": HELD_BACK_REASON, "summary_row_checks": checks, "years": held},
    )


def _state_all(gold: pl.DataFrame) -> pl.DataFrame:
    return gold.filter(
        pl.col("county_fips").is_null() & (pl.col("demographic") == "all")
    )


def check_causes(gold: pl.DataFrame) -> dict:
    """Decisions 3-5 on gold: no cause without a visit (beyond
    ``UNUSED_CAUSES``), the groups and the ``HIERARCHY`` identities, the F02
    codes of October 2022, and Georgia's 2024 Selected Causes Total
    rebuilt. Stops on any break; returns the figures the prose quotes."""
    totals = gold.group_by("cause").agg(pl.col(COUNT).sum())
    no_visits = set(totals.filter(pl.col(COUNT) == 0)["cause"])
    if no_visits != set(UNUSED_CAUSES):
        raise ValueError(
            f"causes with no visit {sorted(no_visits)} != UNUSED_CAUSES "
            f"{sorted(UNUSED_CAUSES)}: revisit decision 3 and the prose."
        )
    keys = ["year", "county_fips", "demographic"]
    wide = gold.pivot(on="cause", index=keys, values=COUNT)
    off = wide.filter(pl.sum_horizontal(list(GROUPS)) != pl.col("all"))
    if off.height:
        raise ValueError(f"the {NUM_GROUPS} groups do not add to all: {off.head(5)}")
    for parent, (children, exact) in HIERARCHY.items():
        gap = pl.col(parent) - pl.sum_horizontal(list(children))
        bad = wide.filter((gap != 0) if exact else (gap < 0))
        if bad.height:
            raise ValueError(f"{parent}'s listed causes break decision 4: {bad.head()}")
    direct, _ = HIERARCHY[OTHER_DEGENERATIVE]
    g31 = wide.select(
        short=pl.col(OTHER_DEGENERATIVE) - pl.sum_horizontal(list(direct)),
        over=pl.sum_horizontal(GROUPS[OTHER_DEGENERATIVE]) - pl.col(OTHER_DEGENERATIVE),
    )
    early = gold.filter(
        pl.col("cause").is_in(F02_CODES_FROM_2022) & (pl.col("year") < F02_NEW_FROM)
    )
    if early[COUNT].sum():
        raise ValueError(f"F02 codes of October 2022 with visits before {F02_NEW_FROM}")
    ga = _state_all(gold)
    ga24 = ga.filter(pl.col("year") == 2024)
    listed = [c for g in GROUPS.values() for c in g if c not in CONTAINED_IN_G31_8]
    selected = ga24.filter(pl.col("cause").is_in(listed))[COUNT].sum()
    if selected != SELECTED_CAUSES_TOTAL_2024:
        raise ValueError(f"Georgia 2024 Selected Causes Total rebuilt as {selected}")
    first_new = ga.filter(
        pl.col("cause").is_in(F02_CODES_FROM_2022) & (pl.col(COUNT) > 0)
    )
    return {
        "g31_listed_over_rows": g31.filter(pl.col("over") > 0).height,
        "g31_listed_over_max": int(g31["over"].max()),
        "g31_direct_short_rows": g31.filter(pl.col("short") > 0).height,
        "g31_direct_short_max": int(g31["short"].max()),
        "f02_new_codes_first_year_georgia": {
            c: int(first_new.filter(pl.col("cause") == c)["year"].min())
            for c in F02_CODES_FROM_2022
        },
        "senile_degeneration_georgia_visits": int(
            ga.filter(pl.col("cause") == "senile_degeneration_of_brain")[COUNT].sum()
        ),
    }


def ethnicity_facts(gold: pl.DataFrame) -> dict:
    """Decision 6: unknown-ethnicity shares (race_unknown / all, all causes)
    for Georgia per year, and the county with the largest share among
    counties with ``UNKNOWN_SHARE_MIN_VISITS``+ visits. Stops if Georgia's
    share ever reaches ``UNKNOWN_SHARE_MAX`` (ethnicity no longer recorded).

    New here: ``_hospital.ethnicity_facts`` does this with a fixed 500-stay
    floor, which no county reaches in this module (the largest, Fulton, had
    337 visits in 2024): a candidate ``min_events`` option for the helper.
    """
    rows = gold.filter(
        (pl.col("cause") == "all")
        & pl.col("demographic").is_in(["all", rt.RACE_UNKNOWN])
    )
    wide = rows.pivot(
        on="demographic", index=["year", "county_fips"], values=COUNT
    ).with_columns(share=pl.col(rt.RACE_UNKNOWN) / pl.col("all"))
    state = wide.filter(pl.col("county_fips").is_null()).sort("year")
    if state["share"].max() >= UNKNOWN_SHARE_MAX:
        raise ValueError(f"Georgia's unknown-ethnicity share: {state}")
    worst = (
        wide.filter(
            pl.col("county_fips").is_not_null()
            & (pl.col("all") >= UNKNOWN_SHARE_MIN_VISITS)
        )
        .sort(["share", "year", "county_fips"], descending=[True, False, False])
        .row(0, named=True)
    )
    shares = dict(state.select("year", "share").iter_rows())
    return {
        "georgia_unknown_share_by_year": {
            str(y): round(s, 6) for y, s in shares.items()
        },
        "georgia_unknown_share_first": round(shares[FIRST_YEAR], 6),
        "georgia_unknown_share_last": round(shares[LAST_YEAR], 6),
        "county_unknown_share_max": {
            "county_fips": worst["county_fips"],
            "county": county_name(worst["county_fips"]),
            "year": worst["year"],
            "share": round(worst["share"], 6),
            "visits": worst["all"],
        },
    }


def withheld_facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Decision 7: the all-ADRD age-adjusted rate's codes (the manifest's
    ``total_cause_adjusted_codes``, per year, level and group).

    Stops unless the all and sex rows carry no code but -5, Georgia's all
    row is published every year, and every county all row without the rate
    has 1-4 visits. Returns the counties withheld a year and the race
    groups' codes.

    New here: ``_hospital.withheld_total_facts`` expects -3 (a count above
    its population in an age group) on those rows and stops on -5, which is
    this module's only code there: a candidate for a helper option.
    """
    by_year = manifest.notes["total_cause_adjusted_codes"]
    big = ("all", *rt.SEX_GROUPS)
    counties: dict[str, int] = {}
    stray: dict[str, int] = {}
    race_codes: dict[str, int] = {}
    state_race_withheld: dict[str, list[str]] = {}
    for year, levels in by_year.items():
        for level, groups in levels.items():
            for demographic, codes in groups.items():
                for code, n in codes.items():
                    if demographic in big and code not in ("-5", "published"):
                        stray[f"{year} {level} {demographic} {code}"] = n
                    elif demographic not in big and code not in ("published", "null"):
                        race_codes[code] = race_codes.get(code, 0) + n
                if (
                    level == "state"
                    and demographic != rt.RACE_UNKNOWN
                    and "published" not in codes
                ):
                    state_race_withheld.setdefault(year, []).append(demographic)
        counties[year] = levels["county"]["all"].get("-5", 0)
    withheld_all = {y: d for y, d in state_race_withheld.items() if "all" in d}
    if stray or withheld_all:
        raise ValueError(
            f"all-ADRD age-adjusted rate: codes besides -5 on all or sex rows "
            f"{stray}, or Georgia's withheld {withheld_all}: revisit the prose"
        )
    county_all = gold.filter(
        pl.col("county_fips").is_not_null()
        & (pl.col("demographic") == "all")
        & (pl.col("cause") == "all")
        & pl.col(KEY_METRIC).is_null()
    )
    if not county_all[COUNT].is_between(1, 4).all():
        raise ValueError(
            f"county all-ADRD rate NULL beside 0 or 5+ visits: {county_all}"
        )
    return {
        "counties_withheld_by_year": counties,
        "counties_withheld_min": min(counties.values()),
        "counties_withheld_max": max(counties.values()),
        "georgia_groups_withheld_by_year": state_race_withheld,
        "race_group_all_cause_codes": race_codes,
    }


def adjusted_minus3_by_visits(codes: dict[str, dict[str, int]]) -> dict[str, int]:
    """Decision 11 (review fix): the rows whose age-adjusted rate OASIS codes
    -3, by the row's visits (``0``, ``1-4``, ``5+``), from the published
    years' race x ethnicity responses (the platform race groups).

    New here: the helper's ``CodeTally`` counts codes per column, not by the
    row's events, and its -3 wording (a count above the population of an age
    group) cannot hold on a row with no visits. Reads one response at a time
    (public helper readers only) and stops unless these rows are exactly the
    -3 cells the tally counted on gold rows.
    """
    rules = rt.page_rules(BRONZE_DIR, MODULE)
    code = KEY_METRIC + rt.CODE
    buckets = {"0": 0, "1-4": 0, "5+": 0}
    for year in PUBLISHED_YEARS:
        for path in rt.response_files(
            BRONZE_DIR, MODULE, year, "race-eth", RATE_TOPIC.causes.slug
        ):
            frame, _ = rt.decode_file(
                path, rules, MEASURES.columns, year=year, fill_dims=["Cause"]
            )
            rows = rt.race_eth_rows(frame.filter(~pl.col("is_summary")))
            visits = rows.filter(
                (pl.col("demographic") != "all") & (pl.col(code) == -3)
            )[COUNT]
            buckets["0"] += int((visits == 0).sum())
            buckets["1-4"] += int(visits.is_between(1, 4).sum())
            buckets["5+"] += int((visits >= 5).sum())
            del frame, rows
    tallied = codes[KEY_METRIC].get("-3", 0)
    if sum(buckets.values()) != tallied:
        raise ValueError(
            f"age-adjusted -3 by visits {buckets} != the {tallied} -3 cells "
            "tallied on gold rows: revisit adjusted_null_meaning"
        )
    return buckets


def adjusted_null_meaning(codes: dict[str, dict[str, int]], f: dict) -> str:
    """The key metric's ``null_meaning``: ``rt.rate_null_meaning``'s, with
    its -3 clause reworded locally (decision 11; the helper is shared)."""
    text = rt.rate_null_meaning(
        codes[KEY_METRIC],
        adjusted=True,
        residual=None,
        event=EVENT,
        no_population=f["no_population_masked"][KEY_METRIC],
    )
    n = codes[KEY_METRIC].get("-3", 0)
    if not n:
        return text
    helper = (
        f"{rt.RATE_CODE_REASONS[-3]}{rt.ADJUSTED_CODE_NOTES[-3]} (code -3, {n:,} rows)"
    )
    if text.count(helper) != 1:
        raise ValueError(f"the helper's -3 clause changed: {text}")
    b = f["adjusted_minus3_by_visits"]
    return text.replace(
        helper,
        "OASIS's code -3, 'numerator greater than denominator', meant for a "
        "count above the population of one of the place and group's age "
        f"groups (code -3, {n:,} rows; {b['0']} of them have no visits at all, "
        "where OASIS states no reason)",
    )


def county_name(fips: str) -> str:
    dim = load_counties_dimension()
    return dim.filter(pl.col("county_fips") == fips)["county_name"].item()


def facts(
    gold: pl.DataFrame, manifest: TransformManifest, codes: dict[str, dict[str, int]]
) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest."""
    rt.assert_pins(gold, PINS, MEASURES)
    rt.assert_pins(gold, HOUSTON_PINS, MEASURES)
    # The no-population mask: the manifest's crude-rate total is exactly the
    # gold rows with no population and no visits, all NULL now; OASIS codes
    # the age-adjusted rate -2 there itself, so the mask NULLs none of it.
    masked = rt.no_population_masked(manifest, MEASURES)
    no_pop = gold.filter((pl.col(POPULATION) == 0) & (pl.col(COUNT) == 0))
    left = no_pop.filter(pl.col(KEY_METRIC).is_not_null() | pl.col(CRUDE).is_not_null())
    if left.height or masked != {CRUDE: no_pop.height, KEY_METRIC: 0}:
        raise ValueError(
            f"no-population mask: manifest {masked}, gold {no_pop.height} rows "
            f"({left.height} still with a rate)"
        )
    # Decision 11: Houston's share of Georgia's 2017 multiracial visits.
    houston_share = HOUSTON_MULTIRACIAL[2017] / GEORGIA_MULTIRACIAL[2017][0]
    out = {
        **check_causes(gold),
        "withheld": withheld_facts(gold, manifest),
        **ethnicity_facts(gold),
        "adjusted_minus3_by_visits": adjusted_minus3_by_visits(codes),
        "houston_share_of_georgia_multiracial_2017": round(houston_share, 6),
        "no_population_masked": masked,
        "no_population_masked_by_demographic": dict(
            sorted(no_pop.group_by("demographic").len().iter_rows())
        ),
    }
    manifest.add_note("prose_facts", out)
    return out


def served_facts(gold: pl.DataFrame) -> dict:
    """Figures the prose quotes about the served (race-masked) gold."""
    # Rows with visits whose key metric OASIS withholds or cannot compute
    # (race_unknown never has a rate).
    published = gold.filter(
        (pl.col(COUNT) > 0) & (pl.col("demographic") != rt.RACE_UNKNOWN)
    )
    # The race-group pins the prose quotes must still be served, but for
    # Houston's masked years, which the prose names as NULL here.
    houston = gold.filter(
        (pl.col("county_fips") == HOUSTON)
        & (pl.col("demographic") == "multiracial")
        & (pl.col("cause") == "all")
        & pl.col("year").is_in(list(HOUSTON_MULTIRACIAL))
    )
    masked = tuple(sorted(houston.filter(pl.col(COUNT).is_null())["year"]))
    if masked != HOUSTON_MASKED_YEARS:
        raise ValueError(f"Houston's race-masked years moved: {masked}")
    served = [p for p in HOUSTON_PINS if p["year"] not in HOUSTON_MASKED_YEARS]
    hosp.served_race_pins(gold, [*PINS, *served], MEASURES)
    top = hosp.highest_row(gold, KEY_METRIC, NATURAL_KEYS)
    # Rows with 5+ visits and no age-adjusted rate: the prose says they are
    # small race groups' county rows.
    odd = published.filter(pl.col(KEY_METRIC).is_null() & (pl.col(COUNT) >= 5))
    if odd.filter(
        pl.col("county_fips").is_null()
        | ~pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS)
    ).height:
        raise ValueError(f"age-adjusted rate NULL on 5+ visits: {odd}")
    return {
        "nonzero_rows": published.height,
        "nonzero_rows_without_rate": published[KEY_METRIC].null_count(),
        "nonzero_rows_without_rate_on_1_to_4": published.filter(
            pl.col(KEY_METRIC).is_null() & pl.col(COUNT).is_between(1, 4)
        ).height,
        "highest_key_metric": {
            **{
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
            "place": (
                f"{county_name(top['county_fips'])} County"
                if top["county_fips"]
                else rt.STATE
            ),
        },
    }


def mask_race(gold: pl.DataFrame, manifest: TransformManifest) -> tuple:
    """Decision 12 on the finished gold: the share on all ADRD causes."""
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

TITLE = "Dementia ER Visits (Alzheimer's Disease and Related Dementias)"
SUMMARY = (
    "Age-adjusted and crude ER visit rates and emergency room visits with an "
    "Alzheimer's or related dementia principal diagnosis (OASIS's ADRD causes, "
    f"nested), by race and ethnicity and sex, Georgia and its counties, "
    f"{YEARS_TEXT} (DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/eradrd"
DEFINITIONS_URL = "https://oasis.state.ga.us/dtt/content/DefADRDER.html"
KNOWN_ISSUES_URL = "https://oasis.state.ga.us/dtt/content/KDIADRDER.htm"

# What a code covers, from OASIS's definitions page for this module (its
# ICD-10-CM codes; DEFINITIONS_URL), where the code alone is not enough. It
# overrides _adrd.ICD10 (our reading of the labels, written for deaths) where
# the page differs: CJD, the F02 subtypes, G31.83 and G31.85.
CAUSE_GLOSS = {
    "all": "every ADRD visit: OASIS's All ADRD Causes",
    "creutzfeldt_jakob_disease": (
        "OASIS's code is A81, the whole category of atypical virus infections of "
        "the central nervous system: CJD (A81.0) and others such as progressive "
        "multifocal leukoencephalopathy (A81.2)"
    ),
    "vascular_dementia": "F01",
    F02: (
        "OASIS: Dementia in Other Diseases classified elsewhere, F02, dementia "
        "caused by another disease such as Parkinson's"
    ),
    "dementia_with_anxiety": "F02.84, F02.A4, F02.B4, F02.C4",
    "dementia_with_behavioral_disturbance": "F02.81-, F02.A1-, F02.B1-, F02.C1-",
    "dementia_with_mood_disturbance": "F02.83, F02.A3, F02.B3, F02.C3",
    "dementia_with_psychotic_disturbance": "F02.82, F02.A2, F02.B2, F02.C2",
    "dementia_without_behavioral_disturbance": "F02.80, F02.A0, F02.B0, F02.C0",
    UNSPECIFIED: "F03, most ADRD visits",
    "huntingtons_disease": "G10",
    "parkinsons_disease_only": (
        "OASIS: Parkinson's Disease Only, G20; every visit for Parkinson's "
        "disease counts, whether or not dementia is recorded"
    ),
    ALZHEIMERS: ("G30; the same visits as alzheimers_disease in er_visits_by_cause"),
    "alzheimers_disease_early_onset": "G30.0",
    "alzheimers_disease_late_onset": "G30.1",
    "other_alzheimers_disease": "G30.8",
    "alzheimers_disease_unspecified": "G30.9",
    OTHER_DEGENERATIVE: (
        "OASIS: Other Degenerative Diseases of the Nervous System, not elsewhere "
        "classified, G31"
    ),
    "frontotemporal_dementia": "G31.09",
    "senile_degeneration_of_brain": (
        "G31.1, almost never a principal diagnosis of an ER visit here"
    ),
    "alcoholic_degeneration_of_nervous_system": (
        "OASIS: Degeneration of Nervous System due to Alcohol (Wernicke-Korsakoff "
        "syndrome), G31.2"
    ),
    G31_8: (
        "G31.8 (grey-matter degeneration, Lewy body disease), which contains "
        "neurocognitive_disorder_with_lewy_bodies and corticobasal_degeneration"
    ),
    "neurocognitive_disorder_with_lewy_bodies": "G31.83, contained in G31.8",
    "corticobasal_degeneration": "G31.85, contained in G31.8",
    "degenerative_nervous_system_disease_unspecified": (
        "OASIS: Degenerative Disease of Nervous System, unspecified, G31.9"
    ),
}

# ER visits, the counterpart of _hospital.COVERAGE_SENTENCE (which defines a
# discharge): decision 2, from OASIS's definitions page and the module page.
COVERAGE_SENTENCE = (
    "An ER visit is one visit to the emergency room of a non-federal acute-care "
    "hospital in Georgia (billing data from the Georgia Hospital Association), "
    "by the patient's county of residence, in the year the patient left the ER, "
    "that did not end in an inpatient admission: OASIS counts an admitted ER "
    "patient as a hospital discharge and keeps ER and discharge data mutually "
    "exclusive. Visits of Georgia residents to other states' or to federal (VA "
    "and military) hospitals are not counted, so counties near another state's "
    "hospitals may look low."
)
POPULATION_SENTENCE = (
    f"{POPULATION} is OASIS's own population (its population module) for the "
    f"place, year and group, the denominator of every crude rate ({COUNT} / "
    f"{POPULATION} x 100,000 reproduces each published crude rate); the race "
    "groups' populations add to all, as do male and female."
)
# The helper's NOT_SERVED_SENTENCE names measures this page does not offer
# (config/data/measureERADRD.json lists the three served measures only).
NOT_SERVED_SENTENCE = (
    "Not served: OASIS's SES-vulnerability rows and payer 'rates' (each divides "
    "by the whole place's population; payer counts stay in bronze), and age "
    "breakdowns."
)


def description_text() -> str:
    return (
        "Emergency room visits of Georgia residents whose principal diagnosis is "
        "Alzheimer's disease or a related dementia, in Georgia DPH OASIS's ADRD "
        f"cause list: all (every ADRD visit), {NUM_GROUPS} cause groups "
        "(unspecified dementia, Alzheimer's disease, Parkinson's disease, "
        "vascular dementia, dementia in other diseases, other degenerative "
        "diseases of the nervous system such as frontotemporal and Lewy body "
        "dementia, Huntington's disease and Creutzfeldt-Jakob disease) and the "
        "subtypes listed in three of them. Georgia and each of its 159 counties, "
        f"{YEARS_TEXT}, overall, by race and ethnicity and by sex: the "
        "age-adjusted ER visit rate per 100,000 (key metric), the crude ER visit "
        "rate per 100,000, the number of ER visits and the population. An ER "
        "visit is one visit to a Georgia non-federal hospital's emergency room "
        "that did not end in admission; a person who visits twice counts twice. "
        f"{HELD_BACK_YEARS[0]} is held back (see limitations). These visits are "
        "also counted in er_visits_by_cause (alzheimers_disease is identical "
        "there): never add figures across the two."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    w = f["withheld"]
    without = f["nonzero_rows_without_rate"] / f["nonzero_rows"]
    other = f["nonzero_rows_without_rate"] - f["nonzero_rows_without_rate_on_1_to_4"]
    top = f["highest_key_metric"]
    worst = f["county_unknown_share_max"]
    held = HELD_BACK_YEARS[0]
    drop = 1 - HELD_BACK_PINS["all"] / GEORGIA_2024[COUNT]
    first_new = f["f02_new_codes_first_year_georgia"]
    return (
        "Counts ER visits, not people (a person who visits twice counts twice), "
        "whose principal diagnosis is an ADRD cause; visits that end in "
        f"admission are inpatient stays, not counted here. {held} is held back: "
        f"OASIS's {held} visits fall {drop:.0%} from {LAST_YEAR}, mostly "
        "unspecified dementia, while all-cause ER visits rose, so far "
        "unexplained. Causes nest: never add them; use cause = 'all'. These "
        "visits are also in er_visits_by_cause: never add the two. Race-group "
        "rates run low (some lack ethnicity; NULL above 20%). "
        f"{rt.AGE_ADJUSTED_SENTENCE} {rt.SUPPRESSION_SENTENCE} "
        f"{hosp.NO_POPULATION_SENTENCE} On cause = 'all', OASIS publishes "
        "Georgia's age-adjusted rate every year (all, male and female) and "
        "withholds it for "
        f"{w['counties_withheld_min']}-{w['counties_withheld_max']} counties a "
        f"year, those with 1-4 visits. {without:.0%} of rows with at least one "
        "visit have no age-adjusted rate, all but "
        f"{other} of them on 1-4 visits (small counties, small groups and rare "
        f"causes); the other {other} are small race groups' county rows whose "
        "age-adjusted rate OASIS cannot compute (null_meaning). What counts: "
        "OASIS assigns each visit the "
        "cause of its principal (first-listed) diagnosis (the module page; its "
        f"definitions page, {DEFINITIONS_URL}, words it as the underlying cause "
        "of illness), so a visit with dementia only as a secondary diagnosis is "
        "not counted; alzheimers_disease equals the Alzheimer's visits of "
        "OASIS's all-cause ER module in every place and year (checked "
        "2026-10-28). "
        f"{COVERAGE_SENTENCE} The {held} hold-back (decided 2026-10-27): "
        f"Georgia's ADRD ER visits were {GEORGIA_2024[COUNT]:,} in {LAST_YEAR} "
        f"and {HELD_BACK_PINS['all']:,} in {held} ({UNSPECIFIED} "
        f"{UNSPECIFIED_2024:,} and {HELD_BACK_PINS[UNSPECIFIED]:,}); {held} stays "
        "out until a later OASIS release or DPH explains the drop. How causes "
        f"add up: the {NUM_GROUPS} groups never overlap and add up to all "
        f"exactly, and so do the subtypes of {ALZHEIMERS} and of {F02}. In "
        f"{OTHER_DEGENERATIVE} (G31), neurocognitive_disorder_with_lewy_bodies "
        f"(G31.83) and corticobasal_degeneration (G31.85) are inside {G31_8} "
        "(G31.8; OASIS's definitions), so the group's seven listed subtypes add "
        f"to more than it on {f['g31_listed_over_rows']:,} rows (by up to "
        f"{f['g31_listed_over_max']} visits); without those two they never "
        f"exceed it and fall at most {f['g31_direct_short_max']} visits short "
        f"on {f['g31_direct_short_rows']} rows (probably Pick's disease, G31.01, "
        "which is not listed: our reading). OASIS's Selected Causes Total "
        f"({SELECTED_CAUSES_TOTAL_2024} for Georgia in {LAST_YEAR}) counts only "
        "the visits in listed subtypes, each once, and is not served. "
        "dementia_with_anxiety, "
        "dementia_with_mood_disturbance and dementia_with_psychotic_disturbance "
        "are ICD-10-CM codes added in October 2022, so no visit could carry them "
        f"before: they have no rows before {F02_NEW_FROM} (rows dropped, not "
        f"served as zeros), {F02_NEW_FROM} covers October-December only, and "
        f"Georgia's first visits come in {min(first_new.values())}-"
        f"{max(first_new.values())}; the mix of the other "
        "dementia_in_other_diseases subtypes shifts then (our reading). Coding "
        "also moved visits between "
        "causes after ICD-10-CM expanded its dementia codes in October 2022 "
        "(our reading): Georgia's vascular_dementia visits fell from "
        f"{VASCULAR[2022]} in 2022 to {VASCULAR[2023]} in 2023 ({VASCULAR[2024]} "
        f"in 2024), across counties, while {F02} rose from {F02_VISITS[2022]} to "
        f"{F02_VISITS[2023]} and {UNSPECIFIED} from {UNSPECIFIED_VISITS[2022]:,} "
        f"to {UNSPECIFIED_VISITS[2023]:,}; OASIS's dementia hospital discharges "
        "break the same way and dementia deaths (ICD-10) do not, so don't read "
        "vascular_dementia's fall as real: follow it with the other dementia "
        "causes, or all, across 2022-2023. senile_degeneration_of_brain (G31.1) "
        f"has {f['senile_degeneration_georgia_visits']} Georgia visits in "
        f"{YEARS_TEXT}, while it is a growing underlying cause of death in "
        "dementia_deaths: hospital and death records code dementia differently, "
        "so compare causes across the two with care. creutzfeldt_jakob_disease is "
        "OASIS's A81, the whole "
        "category of atypical virus infections of the central nervous system. "
        f"{rt.RACE_SENTENCE} {race_mask_sentence(f)} Ethnicity is recorded from "
        f"{FIRST_YEAR}, but some "
        f"hospitals leave it out: {f['georgia_unknown_share_first']:.1%} of "
        f"Georgia's visits in {FIRST_YEAR} are race_unknown (unknown ethnicity "
        f"or race), {f['georgia_unknown_share_last']:.1%} in "
        f"{LAST_YEAR}, and up to {worst['share']:.0%} of a "
        f"county's ({worst['county']}, {worst['year']}: {worst['visits']} "
        "visits), so the race groups' counts and rates run low, most in "
        f"{FIRST_YEAR}; OASIS advises caution with Hispanic figures "
        f"({KNOWN_ISSUES_URL}). Houston County's visits were coded non-Hispanic "
        f"multiracial in 2017 only ({HOUSTON_MULTIRACIAL[2017]} of its "
        f"{HOUSTON_ALL_2017} dementia ER visits, none in 2016 or 2018 in "
        "OASIS's figures, though the race mask NULLs Houston's "
        f"{', '.join(str(y) for y in HOUSTON_MASKED_YEARS)} race rows here; its "
        "all-cause ER visits in er_visits_by_cause jump the same year), so "
        f"Georgia's 2017 multiracial figures ({GEORGIA_MULTIRACIAL[2017][0]} "
        f"visits, age-adjusted {GEORGIA_MULTIRACIAL[2017][1]}, against "
        f"{GEORGIA_MULTIRACIAL[2016][0]} and {GEORGIA_MULTIRACIAL[2018][0]} in "
        f"2016 and 2018; Houston {f['houston_share_of_georgia_multiracial_2017']:.0%}"
        " of them) are inflated: don't read them as a change, and Houston's "
        f"own 2017 multiracial rate ({HOUSTON_MULTIRACIAL_2017_RATE:,}) is a "
        "coding artifact. Hospital records and OASIS's population "
        "estimates can classify race differently (OASIS's definitions say so), "
        "so a small group's rate can be far too high: the highest age-adjusted "
        f"rate, {top[KEY_METRIC]:,.1f} ({top['demographic']}, {top['place']}, "
        f"{top['year']}: {top[COUNT]} visits, population "
        f"{top[POPULATION]}), is kept as published. {POPULATION_SENTENCE} OASIS "
        f"marks no year provisional. {hosp.counties_add_up_sentence()} "
        f"{NOT_SERVED_SENTENCE} tract_geoid is always NULL."
    )


def race_mask_sentence(f: dict) -> str:
    """Decision 12 (after the cut): the shared sentence and its figures."""
    m = f["race_mask"]
    return (
        f"{rt.UNKNOWN_RACE_SENTENCE.format(events=EVENT)} It applies to "
        f"{m['place_years']:,} county-years ({m['counties']} counties, never "
        "Georgia)."
    )


USAGE = (
    "Follow dementia ER visits in a place over time, or compare counties, race "
    f"groups or sexes, with {KEY_METRIC} on cause = 'all': it removes "
    "differences in age mix, and never adds or averages across rows. Causes "
    f"nest, so never sum {COUNT} or {POPULATION} across causes; for one cause, "
    "combine places or groups by adding the counts of rows that have one: "
    f"SUM({COUNT}) * 100000 / SUM({POPULATION}) over rows where {COUNT} is not "
    f"NULL is their crude rate (pooled_rates), equal to {CRUDE} on a single row "
    f"where OASIS publishes it. {hosp.RACE_POOL_SENTENCE} Compare causes only "
    f"within one level: the {NUM_GROUPS} groups with each other, or the "
    "subtypes of one group. Read vascular_dementia with the other dementia "
    "causes, or all, across 2022-2023, when coding moved visits between them. "
    "Pin demographic = 'all' and cause = 'all' for "
    "totals. These are visits, not people. er_visits_by_cause counts the same "
    "visits among all ER visits: never add figures across the two. ER visits "
    "that ended in admission are inpatient stays, counted in OASIS's "
    "discharge data and not here. Read directly with DuckDB over Parquet."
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
        "Principal diagnosis of the ER visit in OASIS's ADRD list, nested: "
        f"{_value('all')}, then {NUM_GROUPS} groups, three of them containing "
        f"the subtypes listed after them. {groups}. The groups never overlap and "
        f"add up to all exactly; the subtypes of {ALZHEIMERS} and {F02} add up "
        f"to their group; in {OTHER_DEGENERATIVE}, two listed subtypes are "
        f"inside {G31_8}, so its listed subtypes overlap. Never sum across "
        "causes. Codes are ICD-10-CM, as OASIS's definitions page lists them "
        f"({DEFINITIONS_URL}); dementia_with_anxiety, "
        "dementia_with_mood_disturbance and dementia_with_psychotic_disturbance "
        f"are codes added in October 2022, with no rows before {F02_NEW_FROM}."
    )


def column_specs(codes: dict[str, dict[str, int]], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    top = f["highest_key_metric"]
    masked = f["no_population_masked"]
    w = f["withheld"]
    ga = GEORGIA_2024
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": LAST_YEAR,
            "description": (
                f"Calendar year the patient left the ER, {YEARS_TEXT} "
                f"({HELD_BACK_YEARS[0]} is held back: see limitations)."
            ),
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
                "(our calculation: all minus those seven; mostly visits of "
                "unknown ethnicity); gender male and female. "
                f"{hosp.RACE_ADD_UP_CLAUSE}, and so do male and female. Where race or "
                "ethnicity is unknown for more than 20% of a county-year's "
                "visits, the race groups' counts and rates are NULL "
                "(limitations)."
            ),
        },
        {
            "name": "cause",
            "type": "string",
            "nullable": False,
            "example": "all",
            # 25 values: above the emitter's 20-value inference, so authored
            # (it declares the `all` total consumers pin), in the page's order.
            "validValues": SERVED_CAUSES.valid_values,
            "short_description": "Alzheimer's or related dementia diagnosis (nested)",
            "description": cause_description(),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "short_description": (
                "Dementia ER visits per 100,000 residents, adjusted for age"
            ),
            "null_meaning": adjusted_null_meaning(codes, f)
            + " "
            + hosp.race_mask_null_meaning(f["race_mask"], EVENT),
            "description": (
                "OASIS's age-adjusted ER visit rate: ADRD ER visits per 100,000 "
                "residents of the place and group, weighted by the year 2000 "
                "U.S. standard million, the fair comparison across places, "
                "groups and years with different age mixes. Never add or "
                "average it across rows. 0 where the group had no visits, "
                "unless OASIS codes the rate instead (-2 where an age group has "
                f"no residents; -3 on {f['adjusted_minus3_by_visits']['0']} rows "
                "with no visits; null_meaning). On cause = 'all' it is "
                "published for Georgia's all, male and female rows every year "
                "and withheld on the all rows of "
                f"{w['counties_withheld_min']}-{w['counties_withheld_max']} "
                f"counties a year (1-4 visits). Georgia {LAST_YEAR}, all ADRD: "
                f"{ga[KEY_METRIC]}. The highest, {top[KEY_METRIC]:,.1f} "
                f"(cause {hosp.tied_text(top)}, {top['demographic']}, "
                f"{top['place']} ({top['county_fips']}), {top['year']}: "
                f"{top[COUNT]} visits{' each' if top['tied'] else ''}, population "
                f"{top[POPULATION]}), is preserved as published (limitations)."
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
                "OASIS's crude ER visit rate: ADRD ER visits per 100,000 "
                f"residents of the place and group ({COUNT} / {POPULATION} x "
                f"100,000). Combine places or groups as SUM({COUNT}) * 100000 / "
                f"SUM({POPULATION}) over rows with a count, within one cause (a "
                "race group pooled over counties leaves out the county-years the "
                "race mask NULLs, so it is not Georgia's). 0 where the group had "
                "no visits; NULL where it has no residents in the place "
                f"({POPULATION} 0). Georgia {LAST_YEAR}, all ADRD: {ga[CRUDE]}."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "null_meaning": hosp.race_mask_null_meaning(f["race_mask"], EVENT),
            "description": (
                "ER visits of residents of the place and group whose principal "
                "diagnosis is in the cause or group, not ending in admission: a "
                "person who visits twice counts twice. OASIS publishes every "
                "count, however small; NULL only by the race mask. A group's "
                "count includes its "
                "subtypes and all includes every group, so never sum across "
                "causes. race_unknown is our subtraction from OASIS's counts. "
                f"Georgia {LAST_YEAR}, all ADRD: {ga[COUNT]:,}."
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


def _nesting_check(parent: str, children: tuple[str, ...], exact: bool) -> dict:
    """``children``'s visits add up to ``parent``'s (``exact``) or to no more
    than it, in every place, year and group, every child of the year present
    (``DROP``). Rows the race mask NULLs are left out."""
    kids = ", ".join(f"'{c}'" for c in children)
    where = f"In every place, year and group, {', '.join(children)}"
    if exact:
        name, op = f"{parent}_subtypes_add_up", "<>"
        description = f"{where} add up to {parent} exactly."
    else:
        name, op = f"{parent}_contains_its_subtypes", ">"
        description = f"{where} add to no more than {parent} (they are inside it)."
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, "
            f"SUM(CASE WHEN cause = '{parent}' THEN {COUNT} END) AS grp, "
            f"SUM(CASE WHEN cause IN ({kids}) THEN {COUNT} END) AS listed, "
            f"COUNT(CASE WHEN cause IN ({kids}) THEN 1 END) AS n "
            "FROM {object} GROUP BY year, county_fips, demographic) "
            f"WHERE grp IS NULL OR listed IS NULL OR listed {op} grp "
            f"OR n <> {hosp.present_count_sql(children, DROP, 'cause')}"
        ),
        "mustBe": 0,
    }


def _nesting(parent: str, children: tuple[str, ...], exact: bool) -> dict:
    return hosp.skip_null_rows(_nesting_check(parent, children, exact), COUNT)


def quality_checks() -> list[dict]:
    known = list(rt.KNOWN_RACE_GROUPS)
    rates = f"({CRUDE} IS NOT NULL OR {KEY_METRIC} IS NOT NULL)"
    groups_in = ", ".join(f"'{g}'" for g in GROUPS)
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
            "name": "crude_rate_published_on_5_or_more_visits",
            "description": (
                "A group with residents and 5 or more visits always has a crude rate."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} >= 5 AND "
                f"{POPULATION} > 0 AND {CRUDE} IS NULL"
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
            "name": "age_adjusted_rate_on_all_and_sex_rows_with_5_or_more_visits",
            "description": (
                "On the all, male and female rows OASIS withholds the "
                "age-adjusted rate only on 1-4 visits: with 5 or more it is "
                "always published (Georgia's every year, on cause = 'all')."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE demographic IN ('all', "
                f"'male', 'female') AND {COUNT} >= 5 AND {KEY_METRIC} IS NULL"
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
        *(
            _nesting(parent, children, exact)
            for parent, (children, exact) in HIERARCHY.items()
        ),
        hosp.dropped_rows_check(
            DROP,
            f"no_rows_of_october_2022_f02_codes_before_{F02_NEW_FROM}",
            (
                f"{', '.join(F02_CODES_FROM_2022)} are ICD-10-CM codes added in "
                f"October 2022: no rows before {F02_NEW_FROM} (no visit could "
                "carry them)."
            ),
        ),
        *hosp.race_mask_checks(
            COUNT, [KEY_METRIC, CRUDE, COUNT], [COUNT], total_where="cause = 'all'"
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
            "County visits add up to Georgia's row (a race group with a masked "
            "county is left out: the two race-group checks below test it).",
            COUNT,
            skip_null=True,
        ),
        *hosp.race_county_checks(COUNT, EVENT),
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
                f"Every year has {NUM_PLACES} places x {len(rt.DEMOGRAPHICS)} "
                f"groups x {NUM_CAUSES} causes, less the three October-2022 F02 "
                f"codes before {F02_NEW_FROM}."
            ),
        ),
        {
            "name": "tract_geoid_always_null",
            "description": "State and county rows only.",
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": f"years_{FIRST_YEAR}_to_{LAST_YEAR}",
            "description": (
                f"The module starts in {FIRST_YEAR}; {HELD_BACK_YEARS[0]} is "
                "held back (decided 2026-10-27)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE year < "
                f"{FIRST_YEAR} OR year > {LAST_YEAR}"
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
            f"{rt.SOURCE}, Alzheimer's Disease and Related Dementia (ADRD) "
            "Emergency Room Visits (Georgia Hospital Association billing data); "
            f"{rt.POPULATION_SOURCE}"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(FIRST_YEAR, LAST_YEAR),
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
                    f"Causes nest: all contains the {NUM_GROUPS} groups, "
                    f"{ALZHEIMERS}, {F02} and {OTHER_DEGENERATIVE} contain their "
                    f"subtypes, and {G31_8} contains "
                    f"{' and '.join(CONTAINED_IN_G31_8)}, so visits summed across "
                    "causes count the same visits more than once; "
                    f"{POPULATION} is the place and group's whole population, "
                    "repeated on every cause row."
                ),
            }
        ],
        pooled_rates=[{"column": CRUDE, "numerator": COUNT, "denominator": POPULATION}],
        search_aliases={
            "en": [
                "alzheimer's ER visits",
                "dementia emergency room",
                "ER dementia patients",
                "parkinson's ER visits",
                "dementia emergency care",
                "ADRD emergency visits",
                "lewy body dementia",
                "vascular dementia",
                "huntington's disease",
            ],
            "es": [
                "urgencias por demencia",
                "emergencias por alzheimer",
                "sala de emergencias demencia",
                "demencia en emergencias",
                "visitas a urgencias",
                "parkinson urgencias",
                "demencia de lewy",
                "demencia vascular",
                "enfermedad de huntington",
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

    combined, codes = build_gold(manifest)
    # The one §4b mask (rates on no population) ran in the helper's year
    # build and is on the manifest; nothing else is impossible on its scale.
    f = facts(combined, manifest, codes)
    # Decision 12, after the pins and the no-population proof (they read the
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
    rt.export_by_year(combined, GOLD_DIR, RATE_TOPIC, PUBLISHED_YEARS)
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

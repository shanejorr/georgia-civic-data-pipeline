"""Transform OASIS ADRD hospital discharges into dementia_hospital_discharges.

Inpatient hospital stays of Georgia residents whose principal diagnosis is
Alzheimer's disease or a related dementia, in OASIS's ADRD cause list
(nested): the all-ADRD total, 8 cause groups and the subtypes listed in
three of them, for Georgia and its 159 counties, 2016-2025: OASIS's
age-adjusted discharge rate per 100,000 (key metric), its crude discharge
rate per 100,000, the number of discharges and OASIS's population, overall,
by race and ethnicity (platform race groups) and by sex.

Bronze: the shared directories ``data/bronze/health/oasis/dtt_dischargeadrd``
(the ADRD Hospital Discharge module's GetData responses: the ``adrdcauses``
batches of the ``none``, ``race-eth`` (two cause batches) and ``sex``
requests, 4 responses a year) and ``data/bronze/health/oasis/dtt_population``
(the Population module, for ``num_population``), both in this topic's
``bronze:`` field. Reading, decoding, the race mapping, the summary-row
cross-checks, the cell codes, the population join, the no-population mask
and the shared prose are the OASIS rate-topic helper
``src/etl/health/oasis/_rate_topic.py``; the measures, the coverage sentence
and the total-cause code tally are the hospital helper ``_hospital.py``; the
ADRD cause list (shared by the deaths, discharge and ER modules) is
``_adrd.py``. This file supplies the year loop (decision 5), the Selected
Causes Total check (decision 4), the served causes, the pins and the prose.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC, family "dementia (ADRD) hospital discharge"): discharges, the
crude discharge rate and the age-adjusted discharge rate measure the same
event; the population is the crude rate's denominator. The module offers no
other measure (``config/data/measureDischargeADRD.json``). SES and payer rows
stay in bronze (decided 2026-10-27; no payer topic is entered for this
module).

Key metric (§4c): ``age_adjusted_discharge_rate_per_100k``
(``rate_per_population``), with **no ``metric_component``** (decided by Shane
2026-10-27, the precedent for every age-adjusted rate). ``pooled_rates``
declares ``discharge_rate_per_100k`` = ``num_discharges`` / ``num_population``
(x 100,000), which ``_rate_topic.check_crude_rate`` proves on every published
crude rate.

Decisions (the run report lists each as made here):

1. **Years 2016-2025**, everything bronze holds (pinned: ``EXPECTED_YEARS``;
   the page's own time list ``timeDischargeADRD.json`` is checked to be
   exactly these years: the module starts in 2016). **All ICD-10-CM**: the
   October 2015 switch from ICD-9-CM is before the module's first year, so
   there is no ICD-9-CM era. 2025 is kept (no decision withholds it, unlike
   dementia ER visits): Georgia's stays rise from 4,057 (2024) to 4,484, with
   no drop, and alzheimers_disease equals the Discharge module's in 2025 as in
   every year (decision 2).
2. **Principal diagnosis, not any diagnosis.** The page says "Causes are
   based on the principal diagnosis, except in cases involving an injury"
   (``config/js/wq.page.dischargeadrd.js``), and the data proves it:
   alzheimers_disease (G30) equals ``hospital_discharges_by_cause``'s
   alzheimers_disease (principal G30, DefMorb.html) on all 17,600 rows of
   2016-2025 (every place, year and group): counts, populations and
   age-adjusted rates, NULLs included; parkinsons_disease_only never exceeds
   its parkinsons_disease (G20-G21), 24-46 stays a year below it in Georgia
   (checked 2026-10-28 against that topic's gold). Georgia's 3,457-4,484 ADRD
   stays a year are under 0.4% of all its stays (2024: 4,057 of 1,105,975);
   dementia as any diagnosis would be far more common. A stay for another
   condition in a patient with dementia is not counted.
3. **Causes nest, and there is a published total.** ``All ADRD Causes`` is a
   listed entry with its own counts and rates, so ``all`` is OASIS's, never
   computed. The data shows, on every place, year and group: the 8 groups
   never overlap and add up to ``all`` exactly (one principal diagnosis per
   stay); Alzheimer's 4 subtypes and dementia_in_other_diseases's subtypes
   add up to their group exactly; in other_degenerative_nervous_system_diseases
   the 7 subtypes add to *more* than the group (Georgia 2024: 370 against
   262), because neurocognitive_disorder_with_lewy_bodies (G31.83) and
   corticobasal_degeneration (G31.85) are also counted inside
   other_specified_degenerative_nervous_system_diseases (G31.8): that cause
   is never below the two together, and with them counted once the subtypes
   fall 1-6 stays a year short of the group in Georgia. (The catalog's "13
   top-level causes ... 4,065 vs 4,057" counted the 5 F02 subtypes as
   top-level: 4,057 + 8.) ``cause`` is ``non_additive`` and no residual is
   computed; the contract checks the exact sums and the containment.
4. **OASIS's ``Selected Causes Total`` counts each stay once.** It equals the
   sum of the selected listed causes minus the Lewy-body and corticobasal
   stays whenever other_specified is selected too, on all 152,950 summary
   rows (Georgia 2024: 1,473, not the 4,057 total): this proves the
   containment in decision 3. The helper checks a nested list's total as
   the plain sum of the selected listed causes, which is false here, so the
   module is read with a flat list (``READ_CAUSES``: every label mapped, no
   helper total check) and :func:`check_selected_causes_total` checks the
   exact rule on every response, before the helper reads it (a second decode
   of the count column; about 30 s).
5. **One cause is left out**: dementia_with_anxiety (an ICD-10-CM subcode
   added in October 2022, our reading) has no stay in any place, year or
   group (``_hospital.build_gold``'s drop rules stop if it gains one,
   :func:`facts` stops if any served cause never has one). The two other
   October-2022 F02 subcodes (dementia_with_mood_disturbance,
   dementia_with_psychotic_disturbance) have no rows before 2022 (Shane,
   2026-10-29, decision 1: drop a row when no value can exist;
   ``_adrd.f02_drop_rules``, as in dementia ER visits); 2022 stays (0 stays,
   October-December only). The helper drops the rows before its
   ``finish_year`` so the rate-code tallies cover served rows only, records
   them as filtered (computed race_unknown rows included) and re-records its
   no-population masked-value events for the served rows only.
6. **Race groups every year.** OASIS's hospital data records ethnicity from
   2016, this module's first year (KDIADRDMorb.html; Georgia's Hispanic
   stays are 28-112 a year, checked every year), so every year has the race
   groups (``_hospital``'s ``race_from`` era never applies). Unknown
   ethnicity counts only in race_unknown: 11.2% of Georgia's stays in 2016,
   0.2%-5.5% since; caveated inside Data Talk's cut, the figures pinned.
   Where it is more than 20% of a county-year's ADRD stays, the race groups
   are masked (decision 11).
7. **No withheld total.** Unlike ``hospital_discharges_by_cause``, OASIS
   publishes the all-ADRD age-adjusted rate for Georgia every year, and
   never codes -3 on an all, male or female total-cause row (checked:
   :func:`withheld_facts`), so the withheld-total prose and
   ``_hospital.withheld_total_facts`` (which also rejects the -5 codes of
   counties with 1-4 stays) are not used. -3 does occur on a few race-group
   rows with 1-4 stays (worded in ``null_meaning``).
8. **Demographics, cell codes, the no-population mask** as in the other rate
   topics (helper decisions 2, 4 and 7). On no-population rows OASIS shows a
   crude rate of 0 but codes the age-adjusted rate -2 itself, so the mask
   touches only the crude rate (as in ``hospital_discharges_by_cause``). On
   many zero-stay rows of small race groups the age-adjusted rate is -2 (an
   age group with no residents) beside a crude rate of 0: NULL, worded.
9. **Coding caveats**, pinned: vascular_dementia fell from 567 Georgia stays
   (2021) and 437 (2022, whose last quarter already used the new codes) to 85
   (2023) while unspecified_dementia rose from 1,026 to 1,215 and 1,551
   (ICD-10-CM expanded its dementia codes in October 2022, our reading), and
   vascular is back to 294 in 2025; the Alzheimer's subtypes shift with
   coding while alzheimers_disease holds steady (other_alzheimers_disease 197
   in 2024, 60 in 2025, as the unspecified subtype rose from 838 to 954;
   late onset 134 in 2016, 356 in 2019); parkinsons_disease_only nearly
   doubled (376 in 2016, 738 in 2025), as in the Discharge module.
10. **Pinned probe values**: Georgia 2016, 2024 and 2025 all ADRD; Fulton and
    Cobb 2024; a race and two sex rows; the catalog's 2024 figures.

11. **Race rows where race or ethnicity is mostly unknown** (Shane,
    2026-10-29, decision 3): in a county-year whose race_unknown share of
    all ADRD stays is above 20%, every known race group's count and both
    rates are NULL, on every cause (``_hospital.mask_unknown_race``; manifest
    note ``unknown_race_masked_place_years``). The row, its population and
    the all, sex and race_unknown rows stay; Georgia is never masked. The
    sums leave the masked rows out; two checks hold the mask both ways.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read; each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is exactly rows x
measures. Rows per response are on the manifest (``files_processed``), and
every decoded row not carried to gold is recorded as filtered with its
reason.

Dedup tie-break: a documented no-op. Each (year, place, group, cause) is
built once; ``sort_col`` = ``num_discharges`` would keep the published count
if a key ever repeated, and the collision guard runs first.

§4b masks: the helper's no-population mask (decision 8) and the race mask
(decision 11). Otherwise
counts are whole numbers >= 0, rates >= 0 and the crude rate is exactly
discharges / population x 100,000 wherever published. Extreme-but-conceivable
values are preserved as published (manifest note ``prose_facts``).

Quality checks authored (§15b): crude rate = discharges / population x
100,000; rates NULL on 1-4 stays; both rates present on 5+ stays; zero stays
-> rates 0 where published; no rate where the population is 0; race_unknown
has no population or rate; population present and the same on every cause;
the 8 groups add up to all; the complete groups add up; no listed cause
exceeds its group; other_specified holds the Lewy-body and corticobasal
stays; the degenerative subtypes, counted once, stay within their group;
the new F02 subcodes have no row before 2022 and no stay before their
pinned first year (psychotic 2024, mood 2025); Georgia's
all-ADRD rates published; race groups, sexes and their populations add to
all; counties add to Georgia (a race group with a masked county is bounded,
and the seven summed exactly, instead); the full grid of each year; the race
mask both ways; tract_geoid NULL; year from 2016. The sums leave out the rows the
race mask NULLs.

Usage:
    uv run python -m src.etl.health.oasis.dementia_hospital_discharges.transform
"""

from __future__ import annotations

import gc
import json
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

TOPIC = "dementia_hospital_discharges"
MODULE = "dischargeadrd"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_dischargeadrd"
GOLD_DIR = Path("data/gold/health/dementia_hospital_discharges")

# Decision 1: every year bronze holds; the module starts in 2016 (its page's
# time list is checked too). A new year stops the run until the dated prose
# (2025 is the newest year) is updated.
FIRST_YEAR = 2016
EXPECTED_YEARS = tuple(range(FIRST_YEAR, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST_YEAR_ADDED = "2026-09-03"  # the Discharge module's update (catalog B3)

MEASURES = hosp.DISCHARGE_MEASURES
KEY_METRIC = MEASURES.adjusted_col
CRUDE = MEASURES.crude_col
COUNT = MEASURES.count_col
POPULATION = rt.POPULATION_COL
EVENT = "stays"  # the plural noun the shared prose uses

# =============================================================================
# 2. The ADRD cause list: read flat in full, served nested without the unused
# =============================================================================

# Decision 5: causes with no stay anywhere, 2016-2025 (the run stops unless
# this is exactly the set of causes with no stay).
UNUSED_CAUSES: tuple[str, ...] = ("dementia_with_anxiety",)
UNUSED_REASON = (
    "adrd_cause_with_no_stay_2016_2025 (dementia_with_anxiety, an ICD-10-CM "
    "subcode added in October 2022, has no stay in any place, year or group; "
    "includes its computed race_unknown rows): left out rather than served as "
    "zeros"
)

# Decision 4: read with every label OASIS returns, as a flat list (the
# helper's nested Selected Causes Total check assumes listed causes never
# overlap; check_selected_causes_total checks this module's rule instead).
NESTED = adrd.cause_list()
READ_CAUSES = rt.CauseList(
    source=adrd.SOURCE,
    slug=adrd.SLUG,
    total_label=adrd.TOTAL_LABEL,
    codes=NESTED.codes,
    exclusive=False,
    residual=None,
)
SERVED_CAUSES = adrd.cause_list(UNUSED_CAUSES)
# Decision 5 as the helper's drop rules: the unused cause's rows of every
# year, and the other October-2022 F02 subcodes' rows before 2022.
DROP = (
    *(
        hosp.DropRule("cause", cause, EXPECTED_YEARS, UNUSED_REASON)
        for cause in UNUSED_CAUSES
    ),
    *adrd.f02_drop_rules(
        EXPECTED_YEARS,
        [c for c in adrd.F02_OCTOBER_2022 if c not in UNUSED_CAUSES],
    ),
)
GROUPS: dict[str, list[str]] = {g: list(c) for g, c in SERVED_CAUSES.groups.items()}
NUM_GROUPS = len(GROUPS)  # 8
NUM_CAUSES = len(SERVED_CAUSES.codes)  # 24, all included
RATE_TOPIC = rt.RateTopic(
    module=MODULE,
    bronze_dir=BRONZE_DIR,
    measures=MEASURES,
    causes=READ_CAUSES,
    first_year=FIRST_YEAR,
)

ALZHEIMERS = "alzheimers_disease"
IN_OTHER_DISEASES = "dementia_in_other_diseases"
DEGENERATIVE = "other_degenerative_nervous_system_diseases"
OTHER_SPECIFIED = "other_specified_degenerative_nervous_system_diseases"
# Decisions 3-4: listed as siblings of other_specified (G31.8) on the page,
# but their stays are inside it (G31.83, G31.85).
INSIDE_OTHER_SPECIFIED: tuple[str, ...] = (
    "neurocognitive_disorder_with_lewy_bodies",
    "corticobasal_degeneration",
)
# Groups whose listed subtypes add up to them exactly (every row).
COMPLETE_GROUPS: tuple[str, ...] = (IN_OTHER_DISEASES, ALZHEIMERS)
# F02 subcodes ICD-10-CM added in October 2022 (our reading): no rows before
# 2022 (DROP), and no stay anywhere before their first year (a quality check),
# when Georgia had the pinned stays: code -> (first year, Georgia's stays).
NEW_SUBCODES_FIRST: dict[str, tuple[int, int]] = {
    "dementia_with_mood_disturbance": (2025, 1),
    "dementia_with_psychotic_disturbance": (2024, 2),
}
NEW_SUBCODES: tuple[str, ...] = tuple(NEW_SUBCODES_FIRST)

# =============================================================================
# 3. Gold schema
# =============================================================================

# The gold layout every OASIS rate topic shares (from the helper's RateTopic).
METRIC_COLUMNS = RATE_TOPIC.metric_columns  # key metric, crude, count, population
STANDARD_COLUMNS = RATE_TOPIC.standard_columns
TARGET_TYPES = RATE_TOPIC.target_types
NATURAL_KEYS = RATE_TOPIC.natural_keys
NUM_PLACES = 160  # Georgia + 159 counties
ROWS_BY_YEAR = {
    y: NUM_PLACES
    * len(rt.DEMOGRAPHICS)
    * (len(adrd.cause_list().codes) - sum(r.applies(y) for r in DROP))
    for y in EXPECTED_YEARS
}

FULTON, COBB = "13121", "13067"
GEORGIA_2024 = {COUNT: 4_057, CRUDE: 36.2, KEY_METRIC: 30.5}
# Decision 3 (the catalog's 2024 figures): Georgia's other degenerative group
# and its subtypes, and dementia_in_other_diseases.
DEGENERATIVE_2024 = {
    DEGENERATIVE: 262,
    "frontotemporal_dementia": 41,
    "senile_degeneration_of_brain": 8,
    "alcoholic_degeneration_of_nervous_system": 50,
    OTHER_SPECIFIED: 146,
    "neurocognitive_disorder_with_lewy_bodies": 103,
    "corticobasal_degeneration": 6,
    "degenerative_nervous_system_disease_unspecified": 16,
}
IN_OTHER_DISEASES_2024 = 8
SELECTED_TOTAL_2024 = 1_473  # Georgia's Selected Causes Total (decision 4)
# Decision 9: Georgia's vascular and unspecified dementia stays, and
# Parkinson's.
VASCULAR = {2021: 567, 2022: 437, 2023: 85, 2025: 294}
UNSPECIFIED = {2021: 1_026, 2022: 1_215, 2023: 1_551}
PARKINSONS = {2016: 376, 2025: 738}
# Review fix 2: the Alzheimer's subtypes swing with coding while the group
# holds steady (Georgia, all).
ALZ_GROUP = {2024: 1_204, 2025: 1_201}
OTHER_ALZ = {2024: 197, 2025: 60}
ALZ_UNSPECIFIED = {2024: 838, 2025: 954}
ALZ_LATE_ONSET = {2016: 134, 2019: 356}

# Probe values and every figure the prose quotes: a re-pull that moves one
# stops the run. Rates compare at OASIS's 0.1.
PINS = [
    rt.state_pin(2024, "all", **GEORGIA_2024),
    *(
        rt.state_pin(year, "all", code, **{COUNT: n})
        for code, (year, n) in NEW_SUBCODES_FIRST.items()
    ),
    rt.state_pin(2016, "all", **{COUNT: 3_839, CRUDE: 37.2, KEY_METRIC: 39.4}),
    rt.state_pin(2025, "all", **{COUNT: 4_484, CRUDE: 39.7, KEY_METRIC: 32.5}),
    {
        "county_fips": FULTON,
        "year": 2024,
        "demographic": "all",
        "cause": "all",
        COUNT: 342,
    },
    {
        "county_fips": COBB,
        "year": 2024,
        "demographic": "all",
        "cause": "all",
        COUNT: 216,
        KEY_METRIC: 25.0,
    },
    rt.state_pin(2024, "black", **{COUNT: 1_179, KEY_METRIC: 36.3}),
    rt.state_pin(2024, "hispanic", **{COUNT: 78, KEY_METRIC: 14.0}),
    rt.state_pin(2024, "male", **{COUNT: 2_048, KEY_METRIC: 35.7}),
    rt.state_pin(2024, "female", **{COUNT: 2_009, KEY_METRIC: 26.6}),
    rt.state_pin(2024, "all", ALZHEIMERS, **{COUNT: 1_204}),
    rt.state_pin(2024, "all", IN_OTHER_DISEASES, **{COUNT: IN_OTHER_DISEASES_2024}),
    *[rt.state_pin(2024, "all", c, **{COUNT: n}) for c, n in DEGENERATIVE_2024.items()],
    *[
        rt.state_pin(y, "all", "vascular_dementia", **{COUNT: n})
        for y, n in VASCULAR.items()
    ],
    *[
        rt.state_pin(y, "all", "unspecified_dementia", **{COUNT: n})
        for y, n in UNSPECIFIED.items()
    ],
    *[
        rt.state_pin(y, "all", "parkinsons_disease_only", **{COUNT: n})
        for y, n in PARKINSONS.items()
    ],
    *[rt.state_pin(y, "all", ALZHEIMERS, **{COUNT: n}) for y, n in ALZ_GROUP.items()],
    *[
        rt.state_pin(y, "all", "other_alzheimers_disease", **{COUNT: n})
        for y, n in OTHER_ALZ.items()
    ],
    *[
        rt.state_pin(y, "all", "alzheimers_disease_unspecified", **{COUNT: n})
        for y, n in ALZ_UNSPECIFIED.items()
    ],
    *[
        rt.state_pin(y, "all", "alzheimers_disease_late_onset", **{COUNT: n})
        for y, n in ALZ_LATE_ONSET.items()
    ],
    rt.state_pin(2016, rt.RACE_UNKNOWN, **{COUNT: 430}),
]

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def check_page_years() -> list[int]:
    """Decision 1: the page's time list is exactly ``EXPECTED_YEARS`` (the
    module starts in 2016, after the ICD-10-CM switch), and bronze holds no
    earlier year. Returns the page's years."""
    path = BRONZE_DIR / "config" / rt.page_script(BRONZE_DIR, MODULE).catalog["times"]
    page = sorted(int(t["value"]) for t in json.loads(path.read_text("utf-8-sig")))
    held = sorted(int(p.name) for p in BRONZE_DIR.iterdir() if p.name.isdigit())
    if page != list(EXPECTED_YEARS) or held != list(EXPECTED_YEARS):
        raise ValueError(
            f"page years {page} / bronze years {held} differ from {YEARS_TEXT}: "
            "update EXPECTED_YEARS and the dated prose"
        )
    return page


def check_selected_causes_total(year: int, rules, checks: dict[str, int]) -> int:
    """Decision 4: OASIS's Selected Causes Total counts each stay once.

    In every response of the year, on every row (places, County Summary and
    every group), it must equal the sum of the selected listed causes minus
    the stays of :data:`INSIDE_OTHER_SPECIFIED` when other_specified is
    selected too (they are inside it). Decodes the count column only.
    Returns Georgia's total in the ``none`` response.
    """
    labels = NESTED.labels
    listed = NESTED.listed_labels
    inside = [labels[c] for c in INSIDE_OTHER_SPECIFIED]
    georgia = None
    for breakdown in rt.BREAKDOWNS:
        for path in rt.response_files(BRONZE_DIR, MODULE, year, breakdown, adrd.SLUG):
            frame, _ = rt.decode_file(
                path, rules, {MEASURES.count: COUNT}, year=year, fill_dims=["Cause"]
            )
            if not (frame["Cause"] == rt.SELECTED_CAUSES).any():
                continue  # one cause selected: no total row (the helper checks)
            dims = [
                c for c in frame.columns if c in (rt.GEO, "Race", "Ethnicity", "Sex")
            ]
            causes = frame.filter(pl.col("Cause") != rt.SELECTED_CAUSES)
            expected = causes.group_by(dims).agg(
                pl.when((pl.col("Cause") == labels[OTHER_SPECIFIED]).any())
                .then(
                    pl.col(COUNT).filter(pl.col("Cause").is_in(listed)).sum()
                    - pl.col(COUNT).filter(pl.col("Cause").is_in(inside)).sum()
                )
                .otherwise(pl.col(COUNT).filter(pl.col("Cause").is_in(listed)).sum())
                .alias("_expected")
            )
            total = frame.filter(pl.col("Cause") == rt.SELECTED_CAUSES).select(
                dims + [COUNT]
            )
            joined = total.join(expected, on=dims, how="left")
            bad = joined.filter(pl.col(COUNT) != pl.col("_expected").fill_null(0))
            if bad.height or joined.height != total.height:
                raise ValueError(
                    f"{path.name}: Selected Causes Total is not the selected listed "
                    "causes counted once (Lewy-body and corticobasal stays inside "
                    f"other_specified) on {bad.height} rows: {bad.head(5)}"
                )
            key = "selected_causes_total_counts_each_stay_once"
            checks[key] = checks.get(key, 0) + joined.height
            if breakdown == "none":
                georgia = int(total.filter(pl.col(rt.GEO) == rt.STATE)[COUNT].item())
    if georgia is None:
        raise ValueError(f"{year}: no Selected Causes Total in the none response")
    return georgia


def zero_stay_codes(frame: pl.DataFrame, year: int) -> int:
    """Decision 8: on rows with residents and no stays, the age-adjusted rate is
    NULL only as OASIS's -2 (an age group with no residents in the place),
    with a crude rate of 0 beside it; stops otherwise. Returns those rows."""
    rows = frame.filter(
        (pl.col(COUNT) == 0) & (pl.col(POPULATION) > 0) & pl.col(KEY_METRIC).is_null()
    )
    odd = rows.filter(
        (pl.col(KEY_METRIC + rt.CODE) != -2).fill_null(True)
        | (pl.col(CRUDE) != 0).fill_null(True)
    )
    if odd.height:
        raise ValueError(
            f"{year}: zero-stay rows with a NULL age-adjusted rate other than "
            f"-2 beside a crude 0: update the prose: {odd.head(5)}"
        )
    return rows.height


def build_gold(
    manifest: TransformManifest, years: tuple[int, ...]
) -> tuple[pl.DataFrame, dict[str, dict[str, int]]]:
    """``_hospital.build_gold`` (every year has race groups: decision 6) with
    decisions 4 and 5: per year, the Selected Causes Total check before the
    helper reads the year, the unused cause dropped (``DROP``, with the
    helper's no-population events re-recorded for the served rows) and the
    zero-stay codes checked before the year is finished. Returns gold and the
    rate-code totals of the served rows."""
    manifest.add_note(
        "cause_hierarchy_oasis_labels",
        adrd.check_page_cause_tree(BRONZE_DIR, MODULE),
    )
    manifest.add_note("cause_groups_served", GROUPS)
    manifest.add_note("page_years", check_page_years())
    selected: dict[str, int] = {}
    zero_minus_2: dict[str, int] = {}

    def before_year(year: int, rules, checks: dict[str, int]) -> None:
        selected[str(year)] = check_selected_causes_total(year, rules, checks)

    def after_drop(frame: pl.DataFrame, year: int) -> None:
        zero_minus_2[str(year)] = zero_stay_codes(frame, year)

    gold, codes = hosp.build_gold(
        RATE_TOPIC,
        years,
        manifest,
        race_from=FIRST_YEAR,
        drop=DROP,
        before_year=before_year,
        after_drop=after_drop,
    )
    # No year precedes FIRST_YEAR, so the helper read every race x ethnicity
    # response: drop its empty "not read" note rather than serve its reason.
    note = manifest.notes.pop(hosp.ETHNICITY_NOTE)
    if note["race_eth_responses_by_year"]:
        raise ValueError(f"race x ethnicity responses skipped: {note}")
    if selected[str(2024)] != SELECTED_TOTAL_2024:
        raise ValueError(f"Georgia's 2024 Selected Causes Total is {selected['2024']}")
    manifest.add_note("selected_causes_total_georgia_none", selected)
    manifest.add_note("zero_stay_rows_age_adjusted_minus_2", zero_minus_2)
    return gold, codes


def _state_all(gold: pl.DataFrame) -> pl.DataFrame:
    return gold.filter(
        pl.col("county_fips").is_null() & (pl.col("demographic") == "all")
    )


def hierarchy_facts(gold: pl.DataFrame) -> dict:
    """Decision 3 on every place, year and group (stops otherwise), and
    Georgia's other-degenerative excess and shortfall a year."""
    keys = ["year", "county_fips", "demographic"]

    def _sum(causes) -> pl.Expr:
        return pl.col(COUNT).filter(pl.col("cause").is_in(list(causes))).sum()

    def _one(cause: str) -> pl.Expr:
        return pl.col(COUNT).filter(pl.col("cause") == cause).first()

    degenerative = GROUPS[DEGENERATIVE]
    once = [c for c in degenerative if c not in INSIDE_OTHER_SPECIFIED]
    sums = gold.group_by(keys).agg(
        total=_one("all"),
        groups=_sum(GROUPS),
        **{f"grp_{g}": _one(g) for g in COMPLETE_GROUPS},
        **{f"sub_{g}": _sum(GROUPS[g]) for g in COMPLETE_GROUPS},
        degen=_one(DEGENERATIVE),
        degen_subtypes=_sum(degenerative),
        degen_once=_sum(once),
        other_specified=_one(OTHER_SPECIFIED),
        inside=_sum(INSIDE_OTHER_SPECIFIED),
    )
    broken = {
        "groups_not_all": sums.filter(pl.col("groups") != pl.col("total")).height,
        **{
            f"{g}_subtypes_not_group": sums.filter(
                pl.col(f"sub_{g}") != pl.col(f"grp_{g}")
            ).height
            for g in COMPLETE_GROUPS
        },
        "inside_above_other_specified": sums.filter(
            pl.col("inside") > pl.col("other_specified")
        ).height,
        "degenerative_once_above_group": sums.filter(
            pl.col("degen_once") > pl.col("degen")
        ).height,
    }
    if any(broken.values()):
        raise ValueError(f"the ADRD hierarchy no longer holds: {broken}")
    ga = (
        sums.filter(pl.col("county_fips").is_null() & (pl.col("demographic") == "all"))
        .sort("year")
        .with_columns(
            excess=pl.col("degen_subtypes") - pl.col("degen"),
            short=pl.col("degen") - pl.col("degen_once"),
        )
    )
    over = sums.filter(pl.col("degen_subtypes") > pl.col("degen"))
    return {
        "degenerative_excess_georgia_min": int(ga["excess"].min()),
        "degenerative_excess_georgia_max": int(ga["excess"].max()),
        "degenerative_short_georgia_min": int(ga["short"].min()),
        "degenerative_short_georgia_max": int(ga["short"].max()),
        "degenerative_subtypes_above_group_rows": over.height,
        "rows_checked": sums.height,
    }


def withheld_facts(manifest: TransformManifest) -> dict:
    """Decision 7: from ``total_cause_adjusted_codes``, the all-ADRD
    age-adjusted rate is never -3 on an all, male or female row, and Georgia's
    is published every year (stops otherwise); tallies the codes on those rows
    (counties with 1-4 stays: -5) and on the race groups."""
    big = ("all", *rt.SEX_GROUPS)
    county_codes: dict[str, int] = {}
    race_codes: dict[str, int] = {}
    for year, levels in manifest.notes["total_cause_adjusted_codes"].items():
        for d in big:
            state = levels["state"][d]
            if state != {"published": 1}:
                raise ValueError(f"{year}: Georgia's all-ADRD {d} rate is {state}")
        for level, groups in levels.items():
            for demographic, codes in groups.items():
                for code, n in codes.items():
                    if code in ("published", "null"):
                        continue
                    if demographic in big:
                        if code == "-3":
                            raise ValueError(
                                f"{year} {level} {demographic}: the all-ADRD rate "
                                "is withheld (-3): word it as in "
                                "hospital_discharges_by_cause"
                            )
                        county_codes[code] = county_codes.get(code, 0) + n
                    else:
                        race_codes[code] = race_codes.get(code, 0) + n
    return {
        "total_cause_codes_all_and_sex_rows": county_codes,
        "total_cause_codes_race_rows": race_codes,
    }


def ethnicity_facts(gold: pl.DataFrame) -> dict:
    """Decision 6: ethnicity is recorded every year (Georgia has Hispanic and
    non-Hispanic stays; stops otherwise); the unknown share (race_unknown /
    all, all ADRD) for Georgia per year and its county maximum (counties with
    at least 50 stays, so the share is not one of a handful)."""
    rows = gold.filter(pl.col("cause") == "all")
    wide = rows.pivot(on="demographic", index=["year", "county_fips"], values=COUNT)
    wide = wide.with_columns(
        share=pl.col(rt.RACE_UNKNOWN) / pl.col("all"),
        known=pl.sum_horizontal([pl.col(g) for g in rt.KNOWN_RACE_GROUPS]),
    )
    state = wide.filter(pl.col("county_fips").is_null()).sort("year")
    if state.filter((pl.col("hispanic") == 0) | (pl.col("known") == 0)).height:
        raise ValueError(f"a year without recorded ethnicity: {state}")
    counties = wide.filter(pl.col("county_fips").is_not_null() & (pl.col("all") >= 50))
    worst = counties.sort(
        ["share", "year", "county_fips"], descending=[True, False, False]
    ).row(0, named=True)
    shares = dict(zip(state["year"], state["share"], strict=True))
    return {
        "georgia_unknown_share_by_year": {
            str(y): round(s, 6) for y, s in shares.items()
        },
        "georgia_hispanic_stays_by_year": {
            str(y): int(n) for y, n in state.select("year", "hispanic").iter_rows()
        },
        "county_unknown_share_max": {
            k: worst[k] for k in ("year", "county_fips", "share", "all")
        },
    }


def rate_facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """The no-population mask (decision 8) and where the key metric is NULL:
    every row with residents and 5 or more stays has both rates (stops
    otherwise), so a NULL rate is 1-4 stays or a -2/-3 code."""
    masked = rt.no_population_masked(manifest, MEASURES)
    no_pop = gold.filter((pl.col(POPULATION) == 0) & (pl.col(COUNT) == 0))
    left = no_pop.filter(pl.col(KEY_METRIC).is_not_null() | pl.col(CRUDE).is_not_null())
    if left.height or masked != {CRUDE: no_pop.height, KEY_METRIC: 0}:
        raise ValueError(
            f"no-population mask: manifest {masked}, gold {no_pop.height} rows "
            f"({left.height} still with a rate)"
        )
    resident = gold.filter(
        (pl.col("demographic") != rt.RACE_UNKNOWN) & (pl.col(POPULATION) > 0)
    )
    unrated = resident.filter(
        (pl.col(COUNT) >= 5) & (pl.col(KEY_METRIC).is_null() | pl.col(CRUDE).is_null())
    )
    if unrated.height:
        raise ValueError(f"a rate is NULL beside 5+ stays: {unrated.head(5)}")
    stays = resident.filter(pl.col(COUNT) > 0)
    zero = resident.filter(pl.col(COUNT) == 0)
    return {
        "no_population_masked": masked,
        "no_population_masked_by_demographic": dict(
            sorted(no_pop.group_by("demographic").len().iter_rows())
        ),
        "rows_with_stays": stays.height,
        "rows_with_stays_without_key_metric": stays[KEY_METRIC].null_count(),
        "zero_stay_rows_with_residents": zero.height,
        "zero_stay_rows_key_metric_null": zero[KEY_METRIC].null_count(),
    }


def served_facts(gold: pl.DataFrame) -> dict:
    """Figures the prose quotes about the served (race-masked) gold: where
    the key metric is NULL beside stays, and the highest rate."""
    resident = gold.filter(
        (pl.col("demographic") != rt.RACE_UNKNOWN) & (pl.col(POPULATION) > 0)
    )
    stays = resident.filter(pl.col(COUNT) > 0)
    zero = resident.filter(pl.col(COUNT) == 0)
    top = hosp.highest_row(gold, KEY_METRIC, NATURAL_KEYS)
    return {
        "rows_with_stays": stays.height,
        "rows_with_stays_without_key_metric": stays[KEY_METRIC].null_count(),
        "zero_stay_rows_with_residents": zero.height,
        "zero_stay_rows_key_metric_null": zero[KEY_METRIC].null_count(),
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
    """Decision 11 on the finished gold: the share on all ADRD causes."""
    return hosp.mask_unknown_race(
        gold,
        manifest,
        count=COUNT,
        columns=[KEY_METRIC, CRUDE, COUNT],
        total=pl.col("cause") == "all",
    )


def facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest."""
    rt.assert_pins(gold, PINS, MEASURES)
    totals = gold.group_by("cause").agg(pl.col(COUNT).sum())
    never = sorted(totals.filter(pl.col(COUNT) == 0)["cause"])
    if never:
        raise ValueError(f"served causes with no stay {never}: add to UNUSED_CAUSES")
    top = hosp.highest_row(gold, KEY_METRIC, NATURAL_KEYS)
    state_all = _state_all(gold).filter(pl.col("cause") == "all").sort("year")
    out = {
        **hierarchy_facts(gold),
        **withheld_facts(manifest),
        **ethnicity_facts(gold),
        **rate_facts(gold, manifest),
        "georgia_all_adrd_stays_by_year": {
            str(y): int(n) for y, n in state_all.select("year", COUNT).iter_rows()
        },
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
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Dementia Hospital Discharges (Alzheimer's Disease and Related Dementias)"
SUMMARY = (
    "Age-adjusted and crude hospital discharge rates and inpatient stays with a "
    "principal diagnosis of Alzheimer's disease or a related dementia (OASIS's "
    "ADRD causes, nested), by race and ethnicity and sex, Georgia and its "
    f"counties, {YEARS_TEXT} (DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/dischargeadrd"
KNOWN_ISSUES_URL = "https://oasis.state.ga.us/dtt/content/KDIADRDMorb.html"

# What a code covers where the code alone is not enough. ICD-10-CM codes are
# our reading of OASIS's labels (it publishes no code list for this module);
# the nesting is checked on the data (decisions 3-4).
CAUSE_GLOSS = {
    "all": (
        "every ADRD stay: OASIS's All ADRD Causes, including Parkinson's, "
        "Huntington's and Creutzfeldt-Jakob disease"
    ),
    "creutzfeldt_jakob_disease": "A81.0",
    "vascular_dementia": "F01",
    IN_OTHER_DISEASES: (
        "F02, dementia in diseases classified elsewhere; its four subtypes add "
        "up to it exactly"
    ),
    "dementia_with_behavioral_disturbance": "an F02 subcode",
    "dementia_with_mood_disturbance": (
        "an F02 subcode, added to ICD-10-CM in October 2022 by our reading; its "
        "first stay is in 2025"
    ),
    "dementia_with_psychotic_disturbance": (
        "an F02 subcode, added to ICD-10-CM in October 2022 by our reading; its "
        "first stays are in 2024"
    ),
    "dementia_without_behavioral_disturbance": "an F02 subcode",
    "unspecified_dementia": "F03",
    "huntingtons_disease": "G10",
    "parkinsons_disease_only": (
        "OASIS: Parkinson's Disease Only, probably G20 alone (our reading: never "
        "above hospital_discharges_by_cause's parkinsons_disease, G20-G21); "
        "every Parkinson's stay counts, whether or not dementia is recorded"
    ),
    ALZHEIMERS: (
        "G30; the same stays as alzheimers_disease in "
        "hospital_discharges_by_cause; its four subtypes add up to it exactly"
    ),
    "alzheimers_disease_early_onset": "G30.0",
    "alzheimers_disease_late_onset": "G30.1",
    "other_alzheimers_disease": "G30.8",
    "alzheimers_disease_unspecified": "G30.9",
    DEGENERATIVE: "OASIS: Other Degenerative Diseases of the Nervous System, G31",
    "frontotemporal_dementia": "G31.09",
    "senile_degeneration_of_brain": "G31.1",
    "alcoholic_degeneration_of_nervous_system": (
        "OASIS: Degeneration of Nervous System Due to Alcohol, G31.2"
    ),
    OTHER_SPECIFIED: (
        "G31.8, which also holds every stay of "
        "neurocognitive_disorder_with_lewy_bodies and corticobasal_degeneration"
    ),
    "neurocognitive_disorder_with_lewy_bodies": (
        "G31.83, also counted in other_specified_degenerative_nervous_system_diseases"
    ),
    "corticobasal_degeneration": (
        "G31.85, also counted in other_specified_degenerative_nervous_system_diseases"
    ),
    "degenerative_nervous_system_disease_unspecified": (
        "OASIS: Degenerative Disease of Nervous System, G31.9"
    ),
}


def description_text() -> str:
    return (
        "Inpatient hospital stays of Georgia residents whose principal diagnosis "
        "is Alzheimer's disease or a related dementia, in Georgia DPH OASIS's ADRD "
        f"cause list: all (every ADRD stay), {NUM_GROUPS} cause groups (Alzheimer's "
        "disease, unspecified dementia, vascular dementia, Parkinson's disease, "
        "other degenerative diseases of the nervous system such as Lewy body "
        "dementia, dementia in other diseases, Huntington's disease and "
        "Creutzfeldt-Jakob disease) and the subtypes listed in three of them. "
        "Georgia and each of its 159 counties, "
        f"{YEARS_TEXT}, overall, by race and ethnicity and by sex: the "
        "age-adjusted discharge rate per 100,000 (key metric), the crude "
        "discharge rate per 100,000, the number of discharges and the "
        "population. A discharge is one stay in a Georgia non-federal hospital, "
        "by the patient's county of residence: a person admitted twice counts "
        "twice. Principal diagnosis only: a stay for another condition in a "
        "patient with dementia is not counted. These stays are also counted in "
        "hospital_discharges_by_cause (alzheimers_disease is the same stays): "
        "never add across the two."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    shares = f["georgia_unknown_share_by_year"]
    first = str(FIRST_YEAR)
    later = [s for y, s in shares.items() if y != first]
    worst = f["county_unknown_share_max"]
    hisp = f["georgia_hispanic_stays_by_year"]
    without = f["rows_with_stays_without_key_metric"] / f["rows_with_stays"]
    zero_null = f["zero_stay_rows_key_metric_null"]
    d = DEGENERATIVE_2024
    stays = f["georgia_all_adrd_stays_by_year"]
    newest, before = EXPECTED_YEARS[-1], EXPECTED_YEARS[-2]
    return (
        "Inpatient stays of Georgia residents in Georgia's non-federal hospitals "
        "whose principal diagnosis is in OASIS's ADRD list (dementias plus "
        "Parkinson's, Huntington's and CJD), by home county: counted per stay, "
        "not per person; stays in other states are missing. all is OASIS's "
        f"total and the {NUM_GROUPS} groups add up to it, but subtypes nest and "
        "overlap: never add causes. OASIS withholds rates on 1-4 stays. Stays of "
        "unknown ethnicity count only in race_unknown, so race-group rates run "
        "low (NULL above 20%). "
        f"{rt.AGE_ADJUSTED_SENTENCE} {rt.SUPPRESSION_SENTENCE} "
        f"{hosp.NO_POPULATION_SENTENCE} {without:.0%} of rows with residents and "
        "at least one stay have no age-adjusted rate, every one of them on 1-4 "
        "stays (small counties, small groups and rare causes); every row with "
        "residents and 5 or more stays has both rates (race_unknown never has a "
        f"rate). On {zero_null:,} rows with no stays OASIS also codes "
        "the age-adjusted rate -2 (NULL), because one of the group's age groups "
        "has no residents in the place (mostly small race groups in small "
        "counties): the crude rate of 0 stands beside it. Principal diagnosis "
        "(OASIS's page; its alzheimers_disease is the same stays as "
        "hospital_discharges_by_cause's in every place, year and group): a stay for "
        "another condition in a patient with dementia is not counted, and every "
        "stay here is also a stay in hospital_discharges_by_cause, so never add "
        "the two topics. The groups never overlap (one principal diagnosis per "
        "stay). Within them, the subtypes of alzheimers_disease and "
        f"{IN_OTHER_DISEASES} add up exactly, but those of {DEGENERATIVE} add to "
        f"more than the group (Georgia {d[DEGENERATIVE]} stays in 2024, its "
        "subtypes "
        f"{sum(v for k, v in d.items() if k != DEGENERATIVE)}): "
        "neurocognitive_disorder_with_lewy_bodies and corticobasal_degeneration "
        f"({d['neurocognitive_disorder_with_lewy_bodies']} and "
        f"{d['corticobasal_degeneration']} in 2024) are also counted in "
        f"{OTHER_SPECIFIED} ({d[OTHER_SPECIFIED]}), as OASIS's own selected "
        "total, which counts each stay once, confirms; counted once, the "
        f"subtypes fall {f['degenerative_short_georgia_min']} to "
        f"{f['degenerative_short_georgia_max']} stays a year short of the group "
        "in Georgia. "
        f"{hosp.COVERAGE_SENTENCE} OASIS's hospital data records ethnicity from "
        f"{FIRST_YEAR}, this module's first year (Georgia: {hisp[str(FIRST_YEAR)]} "
        f"Hispanic stays in {FIRST_YEAR}, {hisp[str(newest)]} in {newest}), but "
        "some hospitals still record none: race_unknown is "
        f"{shares[first]:.1%} of Georgia's stays in {first} and "
        f"{min(later):.1%} to {max(later):.1%} a year since, up "
        f"to {worst['share']:.0%} of a county's in a year (counties with 50 or "
        "more stays); OASIS advises caution with Hispanic figures "
        f"({KNOWN_ISSUES_URL}). {race_mask_sentence(f)} {RACE_DETAIL} "
        "dementia_with_mood_disturbance and dementia_with_psychotic_disturbance "
        "are ICD-10-CM codes added in October 2022, so no stay could carry them "
        f"before: they have no rows before {adrd.F02_RECORDED_FROM} (rows "
        "dropped, not served as zeros; 2022 covers October-December only), and "
        f"no stay before {new_subcodes_text()}. Causes are coded in ICD-10-CM "
        "throughout (the October 2015 switch from ICD-9-CM is before the "
        "module's first year). Coding moved stays between causes: Georgia's "
        f"vascular_dementia fell from {VASCULAR[2021]} stays in 2021 and "
        f"{VASCULAR[2022]} in 2022 (the last quarter of 2022 already used the "
        f"new codes, our reading) to {VASCULAR[2023]} in 2023, while "
        f"unspecified_dementia rose from {UNSPECIFIED[2021]:,} to "
        f"{UNSPECIFIED[2022]:,} and {UNSPECIFIED[2023]:,}, after ICD-10-CM "
        "expanded its dementia codes in October 2022 (our reading), and "
        "vascular_dementia was "
        f"back to {VASCULAR[2025]} in 2025: read the two together, or all, from "
        "2022 on. The Alzheimer's subtypes also shift with coding while "
        f"{ALZHEIMERS} holds steady ({ALZ_GROUP[2024]:,} stays in 2024, "
        f"{ALZ_GROUP[2025]:,} in 2025): other_alzheimers_disease fell from "
        f"{OTHER_ALZ[2024]} to {OTHER_ALZ[2025]} as alzheimers_disease_unspecified "
        f"rose from {ALZ_UNSPECIFIED[2024]} to {ALZ_UNSPECIFIED[2025]}, and "
        f"alzheimers_disease_late_onset ran from {ALZ_LATE_ONSET[2016]} (2016) to "
        f"{ALZ_LATE_ONSET[2019]} (2019): follow {ALZHEIMERS}, not its subtypes, "
        "over time. parkinsons_disease_only nearly doubled "
        f"({PARKINSONS[2016]} stays in 2016, {PARKINSONS[2025]} in 2025), as in "
        "OASIS's Discharge module, and is part of all, so all's rise "
        f"({stays[str(FIRST_YEAR)]:,} stays in {FIRST_YEAR}, {stays[str(newest)]:,} "
        f"in {newest}) is partly Parkinson's. {POPULATION_SENTENCE} {newest}, the "
        f"newest year ({stays[str(before)]:,} stays in {before}, "
        f"{stays[str(newest)]:,} in {newest}), carries the same alzheimers_disease "
        "stays as OASIS's Discharge module, which added it on "
        f"{NEWEST_YEAR_ADDED}; OASIS marks no year provisional. "
        f"{hosp.counties_add_up_sentence()} {NOT_SERVED_SENTENCE} tract_geoid is "
        "always NULL."
    )


def new_subcodes_text() -> str:
    """The new F02 subcodes' first stays: '2024 (psychotic: 2 stays in
    Georgia that year) or 2025 (mood: 1)'."""
    firsts = sorted((y, c, n) for c, (y, n) in NEW_SUBCODES_FIRST.items())
    parts = [
        f"{y} ({c.removeprefix('dementia_with_').removesuffix('_disturbance')}"
        + (f": {n} stays in Georgia that year)" if i == 0 else f": {n})")
        for i, (y, c, n) in enumerate(firsts)
    ]
    return " or ".join(parts)


def race_mask_sentence(f: dict) -> str:
    """Decision 11 (after the cut): the shared sentence and its figures."""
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
POPULATION_SENTENCE = (
    f"{POPULATION} is OASIS's own population (its population module) for the "
    f"place, year and group, the denominator of every crude rate ({COUNT} / "
    f"{POPULATION} x 100,000 reproduces each published crude rate); the race "
    "groups' populations add to all, as do male and female."
)
# The module offers only discharges and the two rates
# (config/data/measureDischargeADRD.json): no deduplicated, significance-flag
# or percent measure to name, unlike _hospital.NOT_SERVED_SENTENCE.
NOT_SERVED_SENTENCE = (
    "Not served: OASIS's SES-vulnerability rows and payer 'rates' (each divides "
    "by the whole place's population; the payer rows stay in bronze) and its "
    "age breakdown."
)

USAGE = (
    "Follow dementia hospitalizations in a place over time, or compare counties, "
    f"race groups or sexes, with {KEY_METRIC} on cause = 'all': it removes "
    "differences in age mix, and never adds or averages across rows. Read "
    "vascular_dementia and unspecified_dementia together from 2022 on, when "
    f"coding moved stays between them, and follow {ALZHEIMERS} rather than its "
    "subtypes over time (coding moves stays among them). Causes nest, so never sum "
    f"{COUNT} or {POPULATION} across causes; for one cause, combine places or "
    f"groups by adding the counts of rows that have one: SUM({COUNT}) * 100000 "
    f"/ SUM({POPULATION}) over rows where {COUNT} is not NULL is their crude "
    f"rate (pooled_rates), equal to {CRUDE} on a single row where OASIS "
    f"publishes it. {hosp.RACE_POOL_SENTENCE} Compare "
    f"causes only within one level: the {NUM_GROUPS} groups with each other, or "
    "the subtypes of one group. Pin demographic = 'all' and cause = 'all' for "
    "totals. These are stays, not people, and every one is also a stay in "
    "hospital_discharges_by_cause: never add figures across the two. Read "
    "directly with DuckDB over Parquet."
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
        "Principal diagnosis of the stay in OASIS's ADRD list, nested: "
        f"{_value('all')}, then {NUM_GROUPS} groups, three of them containing the "
        f"subtypes listed after them. {groups}. The groups never overlap and add "
        f"up to all exactly. The subtypes of {ALZHEIMERS} and {IN_OTHER_DISEASES} "
        f"add up to their group exactly; those of {DEGENERATIVE} add to more than "
        "it, because two of them are also inside "
        f"{OTHER_SPECIFIED}. Never sum across causes. OASIS's dementia_with_anxiety "
        "never has a stay and is not served. ICD-10-CM codes are our reading of "
        "OASIS's labels (it publishes no code list for this module)."
    )


def column_specs(codes: dict[str, dict[str, int]], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    top = f["highest_key_metric"]
    masked = f["no_population_masked"]
    ga = GEORGIA_2024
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
                "(our calculation: all minus those seven; mostly stays of "
                "unknown ethnicity); gender male and female. "
                f"{hosp.RACE_ADD_UP_CLAUSE}, and so do male and female. Where "
                "race or ethnicity "
                "is unknown for more than 20% of a county-year's stays, the race "
                "groups' counts and rates are NULL (limitations)."
            ),
        },
        {
            "name": "cause",
            "type": "string",
            "nullable": False,
            "example": "all",
            # 24 values: above the emitter's 20-value inference, so authored
            # (it declares the `all` total consumers pin).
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
                "Dementia hospital stays per 100,000 residents, adjusted for age"
            ),
            "null_meaning": rt.rate_null_meaning(
                codes[KEY_METRIC],
                adjusted=True,
                residual=None,
                event=EVENT,
                no_population=masked[KEY_METRIC],
            )
            + " "
            + hosp.race_mask_null_meaning(f["race_mask"], EVENT),
            "description": (
                "OASIS's age-adjusted discharge rate: inpatient stays per 100,000 "
                "residents of the place and group, weighted by the year 2000 U.S. "
                "standard million, the fair comparison across places, groups and "
                "years with different age mixes. Never add or average it across "
                "rows. Published on every row with residents and 5 or more stays "
                "(race_unknown never has a rate); 0 where the "
                "group had no stays, unless one of its age groups has no "
                "residents in the place (OASIS codes it -2: NULL, the crude rate "
                f"of 0 beside it); NULL where the group has no residents "
                f"({POPULATION} 0). Georgia 2024, all ADRD: {ga[KEY_METRIC]}. The "
                f"highest, {top[KEY_METRIC]:,.1f} ({hosp.tied_text(top)}, "
                f"{top['demographic']}, county {top['county_fips']}, {top['year']}: "
                f"{top[COUNT]} stays{' each' if top['tied'] else ''}), is "
                "preserved as published: a small group's rate on few stays."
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
                "OASIS's crude discharge rate: stays per 100,000 residents of the "
                f"place and group ({COUNT} / {POPULATION} x 100,000). Combine "
                f"places or groups as SUM({COUNT}) * 100000 / SUM({POPULATION}) "
                "over rows with a count, within one cause (a race group pooled "
                "over counties leaves out the county-years the race mask NULLs, "
                "so it is not Georgia's). 0 where the group had no stays; NULL "
                "where it "
                f"has no residents in the place ({POPULATION} 0). Georgia 2024, "
                f"all ADRD: {ga[CRUDE]}."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "null_meaning": hosp.race_mask_null_meaning(f["race_mask"], EVENT),
            "description": (
                "Inpatient stays (discharges) of residents of the place and group "
                "whose principal diagnosis is the cause or group: a person "
                "admitted twice counts twice. OASIS publishes every count, "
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


def _in(values) -> str:
    return ", ".join(f"'{v}'" for v in values)


def _per_place(select: str, where: str) -> str:
    """SQL: per place, year and demographic, ``select``'s sums, then the rows
    breaking ``where``."""
    return (
        f"SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, {select} "
        "FROM {object} GROUP BY year, county_fips, demographic) "
        f"WHERE {where}"
    )


def hierarchy_checks() -> list[dict]:
    """Decision 3, on every place, year and group."""
    pairs = ", ".join(
        f"('{code}', '{group}')"
        for group, children in GROUPS.items()
        for code in (group, *children)
        if children
    )
    complete = ", ".join(
        f"('{code}', '{group}')"
        for group in COMPLETE_GROUPS
        for code in (group, *GROUPS[group])
    )

    def _by_group(pairs_sql: str, agg: str) -> str:
        return (
            "SELECT year, county_fips, demographic, h.grp, "
            f"SUM(CASE WHEN cause = h.grp THEN {COUNT} END) AS total, "
            f"{agg}(CASE WHEN cause <> h.grp THEN {COUNT} END) AS listed "
            f"FROM {{object}} JOIN (VALUES {pairs_sql}) AS h(code, grp) "
            "ON cause = h.code GROUP BY year, county_fips, demographic, h.grp"
        )

    once = [c for c in GROUPS[DEGENERATIVE] if c not in INSIDE_OTHER_SPECIFIED]
    return [
        {
            "name": "groups_add_up_to_all",
            "description": (
                f"The {NUM_GROUPS} groups never overlap and add up to cause = "
                "'all' exactly, in every place, year and group (every group "
                "present): one principal diagnosis per stay."
            ),
            "dimension": "consistency",
            "query": _per_place(
                f"SUM(CASE WHEN cause = 'all' THEN {COUNT} END) AS total, "
                f"SUM(CASE WHEN cause IN ({_in(GROUPS)}) THEN {COUNT} END) AS grps, "
                f"COUNT(CASE WHEN cause IN ({_in(GROUPS)}) THEN 1 END) AS n",
                f"total IS NULL OR grps IS NULL OR grps <> total OR n <> {NUM_GROUPS}",
            ),
            "mustBe": 0,
        },
        {
            "name": "complete_groups_add_up",
            "description": (
                f"The subtypes of {', '.join(COMPLETE_GROUPS)} add up to their "
                "group exactly, in every place, year and group."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM ({_by_group(complete, 'SUM')}) WHERE "
                "total IS NULL OR listed IS NULL OR listed <> total"
            ),
            "mustBe": 0,
        },
        {
            "name": "no_listed_cause_exceeds_its_group",
            "description": (
                "No subtype has more stays than its group (the subtypes of "
                f"{DEGENERATIVE} add to more, because two of them are also "
                f"inside {OTHER_SPECIFIED}, but none alone exceeds it)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM ({_by_group(pairs, 'MAX')}) WHERE "
                "total IS NULL OR listed IS NULL OR listed > total"
            ),
            "mustBe": 0,
        },
        {
            "name": "other_specified_holds_lewy_body_and_corticobasal_stays",
            "description": (
                f"{OTHER_SPECIFIED} (G31.8) is never below "
                f"{' + '.join(INSIDE_OTHER_SPECIFIED)} (G31.83, G31.85), whose "
                "stays it also counts (OASIS's Selected Causes Total, which counts "
                "each stay once, shows it)."
            ),
            "dimension": "consistency",
            "query": _per_place(
                f"SUM(CASE WHEN cause = '{OTHER_SPECIFIED}' THEN {COUNT} END) "
                "AS os, "
                f"SUM(CASE WHEN cause IN ({_in(INSIDE_OTHER_SPECIFIED)}) THEN "
                f"{COUNT} END) AS inside",
                "os IS NULL OR inside IS NULL OR inside > os",
            ),
            "mustBe": 0,
        },
        {
            "name": "degenerative_subtypes_counted_once_within_group",
            "description": (
                f"Leaving out {', '.join(INSIDE_OTHER_SPECIFIED)} (already in "
                f"{OTHER_SPECIFIED}), the subtypes of {DEGENERATIVE} add to no "
                "more than the group (a few stays are in none of them)."
            ),
            "dimension": "consistency",
            "query": _per_place(
                f"SUM(CASE WHEN cause = '{DEGENERATIVE}' THEN {COUNT} END) AS grp, "
                f"SUM(CASE WHEN cause IN ({_in(once)}) THEN {COUNT} END) AS once",
                "grp IS NULL OR once IS NULL OR once > grp",
            ),
            "mustBe": 0,
        },
    ]


def quality_checks() -> list[dict]:
    known = list(rt.KNOWN_RACE_GROUPS)
    rates = f"({CRUDE} IS NOT NULL OR {KEY_METRIC} IS NOT NULL)"
    return [
        {
            "name": "crude_rate_is_discharges_over_population",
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
            "name": "rates_withheld_on_1_to_4_stays",
            "description": "OASIS withholds rates on 1-4 stays: both rates NULL.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} BETWEEN 1 AND 4 "
                f"AND {rates}"
            ),
            "mustBe": 0,
        },
        {
            "name": "both_rates_on_5_or_more_stays",
            "description": (
                "Every row with residents and 5 or more stays has both rates."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} >= 5 AND "
                f"demographic <> 'race_unknown' AND {POPULATION} > 0 AND "
                f"({CRUDE} IS NULL OR {KEY_METRIC} IS NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "zero_stays_zero_rates",
            "description": (
                "A group with no stays has rates of 0 where published; where it "
                "has no residents they are NULL (no_rate_without_population), and "
                "OASIS codes the age-adjusted rate -2 where an age group has none."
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
        *(hosp.skip_null_rows(c, COUNT) for c in hierarchy_checks()),
        {
            "name": "new_dementia_subcodes_zero_before_first_stay",
            "description": (
                "The F02 subcodes added to ICD-10-CM in October 2022 have no stay "
                "anywhere before their first: "
                + "; ".join(f"{c} {y}" for c, (y, _) in NEW_SUBCODES_FIRST.items())
                + "."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE ("
                + " OR ".join(
                    f"(cause = '{c}' AND year < {y})"
                    for c, (y, _) in NEW_SUBCODES_FIRST.items()
                )
                + f") AND {COUNT} <> 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "georgia_all_adrd_rates_published",
            "description": (
                "OASIS publishes both rates of all ADRD causes for Georgia every "
                "year, overall and by sex (unlike all causes in "
                "hospital_discharges_by_cause, nothing is withheld)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND "
                "cause = 'all' AND demographic IN ('all', 'male', 'female') AND "
                f"({KEY_METRIC} IS NULL OR {CRUDE} IS NULL)"
            ),
            "mustBe": 0,
        },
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
            "County stays add up to Georgia's row (a race group with a masked "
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
                f"groups x {NUM_CAUSES} causes, less {', '.join(NEW_SUBCODES)} "
                f"before {adrd.F02_RECORDED_FROM}."
            ),
        ),
        hosp.dropped_rows_check(
            [r for r in DROP if r.value in NEW_SUBCODES],
            f"no_rows_of_october_2022_f02_codes_before_{adrd.F02_RECORDED_FROM}",
            (
                f"{', '.join(NEW_SUBCODES)} are ICD-10-CM codes added in October "
                f"2022: no rows before {adrd.F02_RECORDED_FROM} (no stay could carry "
                "them)."
            ),
        ),
        *hosp.race_mask_checks(
            COUNT, [KEY_METRIC, CRUDE, COUNT], [COUNT], total_where="cause = 'all'"
        ),
        {
            "name": "tract_geoid_always_null",
            "description": "State and county rows only.",
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": f"year_from_{FIRST_YEAR}",
            "description": f"The module starts in {FIRST_YEAR}.",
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
            f"{rt.SOURCE}, Alzheimer's Disease and Related Dementia (ADRD) Hospital "
            "Discharges (Georgia Hospital Association billing data); "
            f"{rt.POPULATION_SOURCE}"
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
        pooled_min_count=rt.pooled_min_count("stays"),
        non_additive=[
            {
                "column": "cause",
                "reason": (
                    f"Causes nest: all contains the {NUM_GROUPS} groups; "
                    f"{ALZHEIMERS}, {IN_OTHER_DISEASES} and {DEGENERATIVE} contain "
                    f"their subtypes; and {OTHER_SPECIFIED} also contains "
                    f"{' and '.join(INSIDE_OTHER_SPECIFIED)}. Stays summed across "
                    "causes count the same stays more than once; "
                    f"{POPULATION} is the place and group's whole population, "
                    "repeated on every cause row."
                ),
            }
        ],
        pooled_rates=[{"column": CRUDE, "numerator": COUNT, "denominator": POPULATION}],
        search_aliases={
            "en": [
                "alzheimer's hospital stays",
                "dementia hospitalizations",
                "dementia inpatient stays",
                "hospital admissions dementia",
                "parkinson's hospitalizations",
                "ADRD hospitalizations",
                "lewy body dementia",
                "vascular dementia",
                "huntington's disease",
            ],
            "es": [
                "hospitalizaciones por demencia",
                "demencia en hospitales",
                "ingresos por alzheimer",
                "hospitalización parkinson",
                "altas hospitalarias demencia",
                "demencia de lewy",
                "demencia vascular",
                "enfermedad de huntington",
                "estancias hospitalarias",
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
    # Decision 11, after the pins and the no-population proof (they read the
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

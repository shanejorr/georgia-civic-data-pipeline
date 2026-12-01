"""Transform OASIS ambulatory care sensitive conditions (preventable stays).

Inpatient hospital stays (discharges) of Georgia residents for OASIS's 28
ambulatory care sensitive conditions (ACSC: conditions that timely outpatient
care can often keep out of the hospital), in three groups (avoidable, acute,
chronic) and their total, as OASIS's percent of all the group's stays, for
Georgia and its 159 counties, 2000-2025: overall, by sex, by primary payer,
and (from 2016) by race and ethnicity (platform race groups).

Bronze: the shared directories ``data/bronze/health/oasis/dtt_acsc`` (the ACSC
module's GetData responses: the ``none``, ``sex``, ``race-eth``, ``payer``
and ``ses`` requests) and ``data/bronze/health/oasis/dtt_discharge`` (the
Discharge module's ``All Causes`` rows of the same breakdowns: every stay of
the place and group, the percent's denominator), both in this topic's
``bronze:`` field. The ACSC helper ``src/etl/health/oasis/_acsc.py`` (new
with this topic, for ``preventable_er_visits`` too) does the reading,
decoding (first copy of the repeated value list), summary-row and identity
cross-checks, demographic and payer mapping, residuals, the percent proof and
the no-stays mask; it reads through ``_rate_topic`` and ``_payer``'s public
functions. This file supplies the pins, facts, prose and the topic's own
quality checks.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 1, "preventable hospital discharge"):
the ACSC discharge count and OASIS's percent of all discharges measure the
same event; all-cause discharges are the percent's denominator. Family 2, ACSC
ER visits, is ``preventable_er_visits``.

Key metric (§4c): ``pct_of_all_discharges`` (``proportion``), OASIS's
"Percent ACSC Discharges" / 100. OASIS publishes no population rate for ACSC
(catalog B3), so the percent is the only headline. It is a plain ratio of two
published counts (DefACSC.html: "[ACSC discharges / the total number of
discharges] * 100"), so ``num_discharges`` is its ``metric_component``
numerator and ``num_discharges_all_causes`` its denominator; the run proves
percent = 100 x numerator / denominator on every published row (decision 2
of the helper). No ``pooled_rates``: the components already say how to pool.

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (OASIS starts in
   1999), pinned as ``EXPECTED_YEARS``; 2025 was added on 2026-09-03.
2. **The percent** is OASIS's, kept as published / 100; never recomputed
   where withheld (``-5``, exactly the rows with 1-4 stays). Where a group
   had no stays at all in a place, OASIS shows 0: NULL (our mask, recorded
   per year; the helper's decision 4).
3. **The denominator** is the Discharge module's All Causes count of the
   same place, year and group (payer included): proved to reproduce every
   published percent, so payer percents (a payer's ACSC stays over that
   payer's stays) are valid, unlike OASIS's payer *rates*. **Payer is a
   categorical of this topic**, one-way with the demographic rows (OASIS's
   breakdowns are never crossed). Making it a separate topic is Shane's call
   (run report).
4. **SES percents are valid too** (each SES group's own stays; proved on
   every row, manifest note ``summary_row_checks``), but SES rows stay in
   bronze until the demographics dimension has an SES category (run
   report). Some stays have no SES group (the quintiles add to slightly
   less than all; noted).
5. **Conditions nest** (``condition`` ``non_additive``): three groups, each
   exactly the sum of its conditions, adding up exactly to ``all`` (OASIS's
   Total ACSC; the module returns no all-causes row, so ``all`` is never
   computed). A stay counts in one condition at most (OASIS: the first one
   found).
6. **Race groups only from 2016**: OASIS's hospital data records no
   ethnicity before 2016 (checked every run for the ACSC total); earlier
   years carry ``all``, ``male``, ``female`` and the payers.
   ``race_unknown`` (all minus the seven groups, both counts) is exactly
   OASIS's unknown-ethnicity cell (no non-Hispanic stay of unknown race is
   recorded; proved every run), so its percent is OASIS's published one
   (data-review-claude Fix 1).
7. **ICD-10-CM breaks** (October 2015): pinned and caveated. Three
   conditions fall to 0 in every place, group and payer and have no rows
   from then (Shane, 2026-10-29, decision 1: drop a row when no value can
   exist): ``cervical_cancer`` from 2016 (OASIS: no longer an ACSC in
   ICD-10), ``congenital_syphilis`` from 2016 and ``pulmonary_tuberculosis``
   from 2017 (pinned in ``_acsc.UNRECORDED_FROM``; ``_acsc.build_year`` proves
   each dropped row is 0 and records it as filtered). ``failure_to_thrive``
   was in the decision too (from 2016) but has one stay in 2021, so its rows
   are kept as published (0 every other year from 2016; caveated, a report
   item for Shane). PeachCare's payer rows of 2000-2005 are dropped too
   (decision 5a: OASIS records no PeachCare stay before 2006).
8. **Pinned figures**: every number the prose quotes is pinned (``PINS``,
   ``ICD_SHIFT``, ``ZERO_FROM``) or computed from gold and checked
   (``facts``).
9. **Race rows where race or ethnicity is mostly unknown** (Shane,
   2026-10-29, decision 3): in a county-year whose race_unknown share of all
   stays (the denominator, condition and payer all) is above 20%, both
   counts and the percent of every known race group are NULL, on every
   condition (``_acsc.mask_unknown_race``; the share is measured on all
   stays, so the county-years are hospital_discharges_by_cause's). The
   rows, the all, sex, payer and race_unknown rows stay; Georgia is never
   masked. The checks leave the masked rows out of the sums and hold the
   mask both ways.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read; each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is a whole number of
copies of rows x measures and every copy agrees with the first. Rows per
response are on the manifest (``files_processed``); every decoded ACSC row
not carried to gold is recorded as filtered with its reason.

Memory: one response is decoded at a time and each year is finished before
the next is read (``_acsc.build_gold``); gold (1,626,560 rows) is exported
a year at a time.

Dedup tie-break: a documented no-op. Each (year, place, group, payer,
condition) is built once; ``sort_col`` = ``num_discharges`` would keep the
published count if a key ever repeated, and the collision guard runs first.

§4b masks: the no-stays mask (a percent of nothing) and the race mask
(decision 9). Percents above 1
cannot occur (count <= denominator is checked); counts are whole and >= 0.

Quality checks authored (§15b): the helper's (percent = count / all causes;
withheld on 1-4 stays and published otherwise; no percent without stays;
count <= all causes; the denominator the same on
every condition; conditions add up to their group and groups to all; one
breakdown per row; no race groups before 2016; race groups, sexes and payers
add to all for both counts; counties add to Georgia (a race group with a
masked county is bounded, and the seven summed exactly, instead); the full
grid of each
year; no row of a condition or payer where none can be recorded; the race
mask both ways; tract_geoid NULL; year >= 2000).

Usage:
    uv run python -m src.etl.health.oasis.preventable_hospitalizations.transform
"""

from __future__ import annotations

import gc
import logging
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _acsc as ac
from src.etl.health.oasis import _hospital as hosp
from src.etl.health.oasis import _payer as pay
from src.etl.health.oasis import _rate_topic as rt
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "preventable_hospitalizations"
SETTING = ac.DISCHARGES
BRONZE_DIR = ac.ACSC_DIR
GOLD_DIR = Path("data/gold/health/preventable_hospitalizations")

# Every year bronze holds from 2000 on; a new year stops the run until the
# dated prose (2025 is the newest year) is updated.
EXPECTED_YEARS = tuple(range(2000, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST_YEAR_ADDED = "2026-09-03"  # catalog B3 (OASIS update log)
RACE_FROM = SETTING.race_from

KEY_METRIC = SETTING.pct_col  # pct_of_all_discharges
COUNT = SETTING.count_col  # num_discharges
TOTAL = SETTING.total_col  # num_discharges_all_causes
EVENT = SETTING.event  # "stays"

# =============================================================================
# 2. Gold schema (from the setting)
# =============================================================================

METRIC_COLUMNS = SETTING.metric_columns
STANDARD_COLUMNS = SETTING.standard_columns
TARGET_TYPES = SETTING.target_types
NATURAL_KEYS = SETTING.natural_keys

# =============================================================================
# 3. Pinned figures (a re-pull that moves one stops the run)
# =============================================================================

FULTON = "13121"

# Georgia's totals the prose quotes (percent as a proportion, 4 decimals),
# the catalog's probe (Georgia 2024: 205,497 stays, 18.58%) among them.
PINS: list[dict] = [
    ac.state_pin(2024, **{COUNT: 205_497, TOTAL: 1_105_975, KEY_METRIC: 0.1858}),
    ac.state_pin(2025, **{COUNT: 226_635, TOTAL: 1_143_661, KEY_METRIC: 0.1982}),
    ac.state_pin(2000, **{COUNT: 184_301, TOTAL: 944_990, KEY_METRIC: 0.195}),
    ac.state_pin(2000, "male", **{COUNT: 76_200, KEY_METRIC: 0.2082}),
    ac.county_pin(FULTON, 2024, **{COUNT: 18_140, TOTAL: 99_703, KEY_METRIC: 0.1819}),
    ac.state_pin(
        2024, payer="medicare", **{COUNT: 111_331, TOTAL: 451_460, KEY_METRIC: 0.2466}
    ),
    ac.state_pin(
        2024, payer="private_insurance", **{COUNT: 45_818, KEY_METRIC: 0.1362}
    ),
    ac.state_pin(2024, payer="medicaid", **{COUNT: 23_708, KEY_METRIC: 0.1275}),
    ac.state_pin(2024, condition="asthma", **{COUNT: 4_665}),
    ac.state_pin(2024, condition="congestive_heart_failure", **{COUNT: 19_664}),
]

# The ICD-10-CM switch (October 2015): Georgia stays in 2014 (ICD-9-CM) and
# 2017 (ICD-10-CM) of the conditions OASIS's reporting-issues page names as
# breaking, plus vaccine_preventable_conditions (data-review-claude Fix 2).
ICD_SHIFT: dict[str, tuple[int, int]] = {
    "bacterial_pneumonia": (21_426, 59_398),
    "iron_deficiency_anemia": (16_833, 191),
    "kidney_or_urinary_infection": (8_393, 2_128),
    "hypertension": (2_528, 443),
    "diabetes_without_complications": (1_393, 58),
    "diabetes_with_other_complications": (4_289, 7_461),
    "congestive_heart_failure": (28_266, 16_759),
    "vaccine_preventable_conditions": (240, 46),
}
# The groups carry their conditions' breaks (the same years; Fix 2).
ICD_SHIFT_GROUPS: dict[str, tuple[int, int]] = {
    "avoidable_conditions": (28_644, 20_074),
    "acute_conditions": (82_685, 125_332),
    "chronic_conditions": (72_906, 58_030),
    "all": (184_235, 203_436),
}
# Conditions with no rows from these years (decision 7; the helper's
# _acsc.UNRECORDED_FROM): (first year without rows, Georgia's stays the year
# before).
ZERO_FROM: dict[str, tuple[int, int]] = {
    "cervical_cancer": (2016, 160),
    "congenital_syphilis": (2016, 15),
    "pulmonary_tuberculosis": (2017, 63),
}
if {c: y for c, (y, _) in ZERO_FROM.items()} != ac.UNRECORDED_FROM[EVENT]:
    raise ValueError("ZERO_FROM differs from _acsc.UNRECORDED_FROM")
# failure_to_thrive falls to 0 from 2016 too but has one stay since (2021), so
# its rows are kept (decision 7): Georgia's stays in 2015 and since.
FAILURE_TO_THRIVE_BEFORE = {2015: 146}
FAILURE_TO_THRIVE_SINCE = {2021: 1}
# Skin grafts with cellulitis (defined by DRG) is 0 statewide in two single
# years, between ordinary ones.
SKIN_GRAFT_GAPS = {2012: 159, 2013: 0, 2014: 168, 2018: 155, 2019: 0, 2020: 190}
# Nutritional deficiencies (primary or secondary diagnosis) grow 28-fold.
NUTRITION = {2000: 1_404, 2007: 2_064, 2008: 4_950, 2024: 30_423, 2025: 39_775}
# Convulsions and epilepsy trade stays in 2007-2008 (Georgia).
SEIZURE_SHIFT = {"convulsions": (4_292, 2_417), "epilepsy": (1_705, 3_777)}
# The avoidable group, which nutritional deficiencies drive (Georgia).
AVOIDABLE = {2000: 12_403, 2025: 40_946}
# Dehydration, the second-largest part of 2025's rise (Georgia, 2024 and 2025).
DEHYDRATION = {2024: 46_309, 2025: 52_785}


def _pins() -> list[dict]:
    """Every pinned figure as an ``_acsc.assert_pins`` pin."""
    pins = list(PINS)
    for condition, values in (ICD_SHIFT | ICD_SHIFT_GROUPS).items():
        for year, n in zip((2014, 2017), values, strict=True):
            pins.append(ac.state_pin(year, condition=condition, **{COUNT: n}))
    for condition, (first, before) in ZERO_FROM.items():
        pins.append(ac.state_pin(first - 1, condition=condition, **{COUNT: before}))
    for year, n in FAILURE_TO_THRIVE_BEFORE.items():
        pins.append(ac.state_pin(year, condition="failure_to_thrive", **{COUNT: n}))
    for year in range(2016, EXPECTED_YEARS[-1] + 1):
        n = FAILURE_TO_THRIVE_SINCE.get(year, 0)
        pins.append(ac.state_pin(year, condition="failure_to_thrive", **{COUNT: n}))
    for year, n in SKIN_GRAFT_GAPS.items():
        pins.append(
            ac.state_pin(year, condition="skin_grafts_with_cellulitis", **{COUNT: n})
        )
    for year, n in NUTRITION.items():
        pins.append(
            ac.state_pin(year, condition="nutritional_deficiencies", **{COUNT: n})
        )
    for condition, values in SEIZURE_SHIFT.items():
        for year, n in zip((2006, 2008), values, strict=True):
            pins.append(ac.state_pin(year, condition=condition, **{COUNT: n}))
    for condition, values in (
        ("avoidable_conditions", AVOIDABLE),
        ("dehydration", DEHYDRATION),
    ):
        for year, n in values.items():
            pins.append(ac.state_pin(year, condition=condition, **{COUNT: n}))
    return pins


# =============================================================================
# 4. Pipeline steps
# =============================================================================


def build_gold(manifest: TransformManifest, years: tuple[int, ...]) -> pl.DataFrame:
    """The page's lists checked, then every year read and finished one at a
    time (``_acsc.build_gold``)."""
    manifest.add_note("condition_tree_oasis_labels", ac.check_page_conditions())
    manifest.add_note(
        "condition_groups", {g: list(c) for g, c in SETTING.groups.items()}
    )
    manifest.add_note("payer_lists", ac.check_page_payers(SETTING))
    ac.check_denominator_years(SETTING, years)
    return ac.build_gold(SETTING, years, manifest)


def _state(gold: pl.DataFrame) -> pl.DataFrame:
    return gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col("demographic") == "all")
        & (pl.col("payer") == "all")
    )


def facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest."""
    ac.assert_pins(gold, _pins(), SETTING)
    # The no-stays mask: the manifest's total is exactly the gold rows with
    # no stays at all.
    masked = ac.no_events_masked(manifest, SETTING)
    no_stays = gold.filter(pl.col(TOTAL) == 0)
    if no_stays.height != masked or no_stays[KEY_METRIC].null_count() != masked:
        raise ValueError(f"no-stays mask: manifest {masked}, gold {no_stays.height}")
    by_slice = no_stays.with_columns(
        pl.when(pl.col("payer") != "all")
        .then(pl.lit("payer"))
        .otherwise(pl.col("demographic"))
        .alias("slice")
    )
    # PeachCare: the first year Georgia has any stay (its 0s before are
    # place-years with no stays at all, NULL by the mask).
    peach = _state_payer(gold, "peachcare")
    peach_first = int(peach.filter(pl.col(TOTAL) > 0)["year"].min())
    # Unknown ethnicity: its stays' ACSC share against all stays' (Georgia).
    state_rows = gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col("payer") == "all")
        & (pl.col("condition") == "all")
        & (pl.col("year") >= RACE_FROM)
        & pl.col("demographic").is_in(["all", rt.RACE_UNKNOWN])
    ).with_columns((pl.col(COUNT) / pl.col(TOTAL)).alias("share"))
    unknown_pct = {
        str(y): round(s, 4)
        for y, s in state_rows.filter(pl.col("demographic") == rt.RACE_UNKNOWN)
        .select("year", "share")
        .sort("year")
        .iter_rows()
    }
    newest = EXPECTED_YEARS[-1] - 1  # 2024: the last year before the 2025 jump
    unknown_newest = unknown_pct[str(newest)]
    if unknown_newest <= PINS[0][KEY_METRIC]:
        raise ValueError("unknown-ethnicity stays are no longer more often ACSC")
    # Highest county percent of all ACSC stays (counties with 1,000+ stays).
    county_all = gold.filter(
        pl.col("county_fips").is_not_null()
        & (pl.col("demographic") == "all")
        & (pl.col("payer") == "all")
        & (pl.col("condition") == "all")
        & (pl.col(TOTAL) >= 1000)
    )
    top = hosp.top_row(county_all, KEY_METRIC, ("year", "county_fips"))
    low = hosp.top_row(
        county_all, KEY_METRIC, ("year", "county_fips"), descending=False
    )
    state = _state(gold).filter(pl.col("condition") == "all").sort("year")
    out = {
        "no_stays_masked": masked,
        "no_stays_masked_by_slice": dict(
            sorted(by_slice.group_by("slice").len().iter_rows())
        ),
        "peachcare_first_year_with_stays": peach_first,
        **ac.ethnicity_facts(gold, SETTING),
        "race_unknown_acsc_share_by_year": unknown_pct,
        "georgia_pct_by_year": {
            str(y): round(p, 4) for y, p in state.select("year", KEY_METRIC).iter_rows()
        },
        "highest_county_pct": {
            k: top[k] for k in ("year", "county_fips", KEY_METRIC, COUNT, TOTAL)
        },
        "lowest_county_pct": {
            k: low[k] for k in ("year", "county_fips", KEY_METRIC, COUNT, TOTAL)
        },
    }
    manifest.add_note("prose_facts", out)
    return out


def served_facts(gold: pl.DataFrame) -> dict:
    """Figures the prose quotes about the served (race-masked) gold."""
    # Withheld percents among rows with ACSC stays.
    with_stays = gold.filter(pl.col(COUNT) > 0)
    return {
        "rows_with_stays": with_stays.height,
        "rows_with_stays_withheld": with_stays[KEY_METRIC].null_count(),
    }


def _state_payer(gold: pl.DataFrame, payer: str) -> pl.DataFrame:
    return gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col("payer") == payer)
        & (pl.col("condition") == "all")
    ).sort("year")


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Preventable Hospitalizations (OASIS Ambulatory Care Sensitive Conditions)"
SUMMARY = (
    "Share of inpatient hospital stays that are for preventable (ambulatory care "
    "sensitive) conditions, by condition, sex, payer and race (from 2016), Georgia "
    f"and its counties, {YEARS_TEXT} (DPH OASIS)."
)


def description_text() -> str:
    return (
        "Inpatient hospital stays (discharges) of Georgia residents for "
        "ambulatory care sensitive conditions (preventable hospitalizations): "
        "conditions such as asthma, diabetes complications, heart failure, "
        "bacterial pneumonia or dehydration that timely outpatient care can "
        "often keep out of the hospital, in Georgia DPH OASIS's list of "
        f"{len(SETTING.conditions)} conditions in {len(ac.GROUPS)} groups (avoidable, "
        "acute, chronic). Key metric: OASIS's percent of all the group's stays "
        f"that are for the condition, as a proportion, with the condition's "
        f"stays and all stays beside it. Georgia and each of its 159 counties, "
        f"{YEARS_TEXT}, overall, by sex and by primary payer, and by race and "
        f"ethnicity from {RACE_FROM}. A stay is one inpatient stay in a Georgia "
        "non-federal hospital, by the patient's county of residence: a person "
        "admitted twice counts twice. OASIS publishes no population rate for "
        "these conditions. hospital_discharges_by_cause counts the same stays by "
        "cause (its all-cause count is this topic's denominator): never add "
        "across the two."
    )


LIMITATIONS_LEAD = (
    "OASIS's percent of all inpatient stays that are for a preventable "
    "(ambulatory care sensitive) condition, not a rate per resident. Stays of "
    "Georgia residents in Georgia's non-federal hospitals only. Conditions nest: "
    "never add groups and conditions together. The October 2015 switch to "
    "ICD-10-CM breaks several conditions' series; three have no rows after "
    f"it. Race groups start in {RACE_FROM} (NULL above 20% unknown). OASIS "
    "withholds the percent on 1-4 stays (NULL)."
)


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    shift = "; ".join(
        f"{c} {a:,} in 2014 and {b:,} in 2017" for c, (a, b) in ICD_SHIFT.items()
    )
    groups = ", ".join(
        f"{'all conditions' if c == 'all' else c} {a:,} and {b:,}"
        for c, (a, b) in ICD_SHIFT_GROUPS.items()
    )
    since = ", ".join(f"{n} in {y}" for y, n in FAILURE_TO_THRIVE_SINCE.items())
    zeros = "; ".join(
        f"{c} ({before:,} stays in {first - 1}; no rows from {first})"
        for c, (first, before) in ZERO_FROM.items()
    )
    ftt = FAILURE_TO_THRIVE_BEFORE
    grafts = SKIN_GRAFT_GAPS
    nut = NUTRITION
    conv, epi = SEIZURE_SHIFT["convulsions"], SEIZURE_SHIFT["epilepsy"]
    eth = f["county_unknown_share_max"]
    withheld = f["rows_with_stays_withheld"] / f["rows_with_stays"]
    newest = EXPECTED_YEARS[-1]
    p24, p25 = PINS[0], PINS[1]
    unknown_24 = f["race_unknown_acsc_share_by_year"][str(newest - 1)]
    return (
        f"{LIMITATIONS_LEAD} {ac.LIST_SENTENCE} The percent divides by all of the "
        "group's stays (every cause, childbirth and newborns included), so it "
        "shows how much of a place's hospital use is for these conditions: a "
        "place with many births or surgeries shows a lower percent for the same "
        "preventable stays. A stay counts in one condition at most (OASIS reports "
        f"the first one found). {hosp.COVERAGE_SENTENCE} {withheld:.0%} of rows "
        "with at least one preventable stay have no percent (1-4 stays, mostly "
        "small counties, groups and conditions). Where a group had no stays at "
        f"all in a place ({TOTAL} 0) the percent is NULL: OASIS shows 0, but a "
        f"percent of nothing is undefined (our mask, {f['no_stays_masked']:,} "
        "rows). ICD-9-CM codes until September 2015 and ICD-10-CM from October "
        f"2015, 2015 mixing both: Georgia's {shift}. The groups carry their "
        f"conditions' breaks: {groups}. Three conditions fall to 0 in every "
        "place, group and payer, and no stay can carry them from then, so they "
        f"have no rows (dropped, not served as zeros): {zeros}. OASIS says "
        "cervical cancer is no longer an ACSC in ICD-10; the other two have "
        "ICD-10-CM codes, but no stay carries OASIS's definitions (our reading). "
        f"failure_to_thrive falls from {ftt[2015]} stays in 2015 to 0 from 2016 "
        f"except {since}, so it keeps its rows; its 0s are true counts under "
        "OASIS's definition, which rarely captures failure to thrive in "
        "ICD-10-CM codes (our reading): they do not mean the condition went "
        "away. skin_grafts_with_cellulitis (defined by DRG) is 0 in "
        f"every place in 2013 and 2019 ({grafts[2012]:,}, {grafts[2013]}, "
        f"{grafts[2014]:,} stays in 2012-2014; {grafts[2018]:,}, {grafts[2019]}, "
        f"{grafts[2020]:,} in 2018-2020): not real. nutritional_deficiencies, "
        "which count secondary diagnoses too, grew from "
        f"{nut[2000]:,} stays (2000) to {nut[2024]:,} (2024) and {nut[2025]:,} "
        f"(2025), with a jump in 2008 ({nut[2007]:,} to {nut[2008]:,}), and drive "
        f"avoidable_conditions ({AVOIDABLE[2000]:,} stays in 2000, "
        f"{AVOIDABLE[2025]:,} in 2025): probably more coding of malnutrition, not "
        "more of it (our reading). convulsions and epilepsy trade stays in "
        f"2007-2008 (convulsions {conv[0]:,} in 2006, {conv[1]:,} in 2008; "
        f"epilepsy {epi[0]:,} and {epi[1]:,}), a coding move (our reading). In "
        f"{newest}, the newest year, Georgia's preventable stays rose to "
        f"{p25[COUNT]:,} ({p25[KEY_METRIC]:.2%} of all stays) from {p24[COUNT]:,} "
        f"({p24[KEY_METRIC]:.2%}) in {newest - 1}, led by nutritional "
        f"deficiencies ({nut[2024]:,} to {nut[2025]:,}) and dehydration "
        f"({DEHYDRATION[2024]:,} to {DEHYDRATION[2025]:,}); OASIS documents no "
        "reason. OASIS's hospital data records "
        f"no ethnicity before {RACE_FROM}; from {RACE_FROM}, "
        f"{f['georgia_unknown_share_min']:.1%} to {f['georgia_unknown_share_max']:.1%} "
        "of Georgia's preventable stays a year are race_unknown (mostly unknown "
        f"ethnicity), up to {eth['share']:.0%} of a county's in a year, and stays "
        f"of unknown ethnicity are more often preventable ({unknown_24:.1%} in "
        f"{newest - 1}, against {p24[KEY_METRIC]:.1%} for all), so the race groups' "
        "percents may run low (our reading). race_unknown, all minus the seven "
        "race groups (our calculation, both counts), is in every row OASIS's own "
        "unknown-ethnicity group, since OASIS records no non-Hispanic stay of "
        "unknown race; its percent is OASIS's. "
        f"{race_mask_sentence(f)} "
        f"{ac.RACE_SENTENCE} A payer's percent divides by that payer's own "
        f"stays. {pay.CODING_CAUTION} PeachCare has no rows before "
        f"{f['peachcare_first_year_with_stays']} (no stay recorded it, so no "
        "value can exist). "
        "OASIS's payer and race breakdowns are never crossed. "
        f"{ac.SES_SENTENCE} {ac.ISSUES_SENTENCE} The conditions are defined "
        "differently from hospital_discharges_by_cause's causes (asthma there is "
        "not the same count as asthma here). "
        f"{newest} was added to OASIS on {NEWEST_YEAR_ADDED}; OASIS marks no year "
        f"provisional. {hosp.counties_add_up_sentence(RACE_FROM)} tract_geoid "
        "is always NULL."
    )


def race_mask_sentence(f: dict) -> str:
    """Decision 9 (after the cut): the ACSC sentence and its figures."""
    m = f["race_mask"]
    return (
        f"{ac.RACE_MASK_SENTENCE.format(events=EVENT)} It applies to "
        f"{m['place_years']:,} county-years ({m['counties']} counties, never "
        "Georgia), the same as hospital_discharges_by_cause's."
    )


USAGE = (
    "Look up a condition or group in a place and year, or follow it over time, "
    f"with {KEY_METRIC}. Pin demographic = 'all', payer = 'all' and condition = "
    "'all' for totals; race groups exist from "
    f"{RACE_FROM}, and payer rows only with demographic = 'all'. Combine places, "
    f"years or groups within one condition as SUM({COUNT}) / SUM({TOTAL}), never "
    f"an average of percents. {ac.RACE_POOL_SENTENCE} Conditions nest, so "
    f"never sum {COUNT} across groups "
    f"and conditions together, and never sum {TOTAL} across conditions. Compare "
    "places with care: the percent also moves with everything else that puts a "
    "place's residents in the hospital (births, surgery). Avoid trends across "
    "2015-2016 for the conditions and groups the ICD-10-CM switch broke "
    "(limitations). These are stays, not "
    "people. hospital_discharges_by_cause counts the same stays by cause: never "
    "add figures across the two. Read directly with DuckDB over Parquet."
)


def column_specs(f: dict, codes: dict[str, int]) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    p24 = PINS[0]
    condition = ac.condition_column(SETTING)
    zeros = ", ".join(f"{c} from {first}" for c, (first, _) in ZERO_FROM.items())
    condition["description"] += (
        f" No rows of {zeros}: no stay can carry them then (dropped, not served "
        "as zeros); failure_to_thrive is 0 from 2016 but one stay in 2021; "
        "skin_grafts_with_cellulitis is 0 in 2013 and 2019 (limitations)."
    )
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
            "example": "13121",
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
        ac.demographic_column(SETTING),
        ac.payer_column(SETTING),
        condition,
        ac.percent_column(
            SETTING,
            label="Percent of All Stays",
            codes=codes,
            masked=f["no_stays_masked"],
            example=(
                f"Georgia {2024}, all conditions: {p24[KEY_METRIC]} "
                f"({p24[COUNT]:,} of {p24[TOTAL]:,} stays); the highest county "
                f"figure (1,000+ stays) is {f['highest_county_pct'][KEY_METRIC]:.4f} "
                f"(county {f['highest_county_pct']['county_fips']}, "
                f"{f['highest_county_pct']['year']}), preserved as published."
            ),
            race_mask=f["race_mask"],
        ),
        ac.count_column(
            SETTING,
            "Inpatient stays (discharges) for an ambulatory care sensitive "
            "condition, by principal diagnosis unless the condition's definition "
            "says otherwise; a person admitted twice counts twice.",
            race_mask=f["race_mask"],
        ),
        ac.total_column(
            SETTING,
            "hospital_discharges_by_cause",
            "hospital_discharges_by_payer",
            race_mask=f["race_mask"],
        ),
    ]


# =============================================================================
# 6. Quality checks (§15b)
# =============================================================================


def quality_checks() -> list[dict]:
    """The helper's checks (the dropped conditions and payer rows, the grid of
    each year and the race mask included)."""
    return ac.quality_checks(SETTING, EXPECTED_YEARS)


def emit_contract(f: dict, codes: dict[str, int]) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(),
        title=TITLE,
        summary=SUMMARY,
        columns=column_specs(f, codes),
        source=(
            f"{rt.SOURCE}, Ambulatory Care Sensitive Conditions (ACSC discharges "
            "and Percent ACSC Discharges) and Hospital Discharges (All Causes, the "
            "denominator); Georgia Hospital Association billing data"
        ),
        source_url=ac.SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations_text(f),
        usage=USAGE,
        quality_checks=quality_checks(),
        # OASIS withholds percents (never counts): NULL means withheld or
        # undefined; a 0 count is OASIS's own zero (its null cell).
        suppressed_to_null=True,
        zero_is_real=True,
        pooled_min_count=rt.pooled_min_count("stays", "percents"),
        non_additive=[ac.condition_non_additive(SETTING)],
        search_aliases={
            "en": [
                "avoidable hospitalizations",
                "preventable hospital stays",
                "ACSC",
                "avoidable admissions",
                "asthma hospitalizations",
                "diabetes hospitalizations",
                "heart failure hospitalizations",
                "pneumonia hospitalizations",
                "uninsured hospitalizations",
                "medicaid avoidable stays",
            ],
            "es": [
                "hospitalizaciones evitables",
                "hospitalizaciones prevenibles",
                "estadías evitables en hospitales",
                "ACSC",
                "hospitalizaciones por asma",
                "hospitalizaciones por diabetes",
                "insuficiencia cardíaca hospitalizaciones",
                "neumonía hospitalizaciones",
                "hospitalizaciones sin seguro",
                "hospitalizaciones medicaid",
            ],
        },
    )


# =============================================================================
# 7. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    years = rt.check_bronze_years(SETTING, EXPECTED_YEARS)
    combined = build_gold(manifest, years)
    # The one §4b mask (no percent without stays) ran in the helper's year
    # build and is on the manifest; nothing else is impossible on its scale.
    f = facts(combined, manifest)
    codes = ac.percent_codes(manifest, SETTING)
    # Decision 9, after the pins and the no-stays proof (they read the
    # published counts); the prose's figures about served rows follow it.
    combined, f["race_mask"] = ac.mask_unknown_race(combined, manifest, SETTING)
    f |= served_facts(combined)
    manifest.add_note("prose_facts", f)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(
        combined,
        required_non_null=["year", "demographic", "payer", "condition"],
    )

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    ac.export_by_year(combined, GOLD_DIR, SETTING, years)
    manifest.write(GOLD_DIR)

    emit_contract(f, codes)

    # Free the gold frame first: the validator's DuckDB pass would otherwise
    # stack on it (the machine is shared).
    rows = combined.height
    del combined
    gc.collect()
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {rows:,} rows")


if __name__ == "__main__":
    main()

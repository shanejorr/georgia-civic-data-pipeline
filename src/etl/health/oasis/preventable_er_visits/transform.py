"""Transform OASIS ambulatory care sensitive conditions (preventable ER visits).

Emergency room visits of Georgia residents that did not end in an inpatient
admission, for OASIS's 28 ambulatory care sensitive conditions (ACSC:
conditions that timely outpatient care can often keep from needing hospital
care), in three groups (avoidable, acute, chronic) and their total, as
OASIS's percent of all the group's ER visits, for Georgia and its 159
counties, 2002-2025: overall, by sex, by primary payer, and (from 2016) by
race and ethnicity (platform race groups).

Bronze: the shared directories ``data/bronze/health/oasis/dtt_acsc`` (the ACSC
module's GetData responses: the ``none``, ``sex``, ``race-eth``, ``payer``
and ``ses`` requests) and ``data/bronze/health/oasis/dtt_er`` (the ER
module's ``All Causes`` rows of the same breakdowns: every ER visit of the
place and group, the percent's denominator), both in this topic's ``bronze:``
field. The ACSC helper ``src/etl/health/oasis/_acsc.py`` (its ``ER_VISITS``
setting) does the reading, decoding (first copy of the repeated value list),
summary-row and identity cross-checks, demographic and payer mapping,
residuals, the percent proof and the no-visits mask. This file supplies what
the helper leaves to a sibling (its docstring): the check that 2000-2001
hold no ER data, the check against the sibling ER topics' gold, the ER
coding breaks and zeros, pins, facts, prose and the topic's own quality
checks. The helper is not edited; where its contract wording is
inpatient-only, this file rewrites it (``percent_column_er``,
``total_column_er``).

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 2, "preventable ER visit"): the ACSC ER
visit count and OASIS's percent of all ER visits measure the same event;
all-cause ER visits are the percent's denominator. Family 1, ACSC inpatient
stays, is ``preventable_hospitalizations``.

Key metric (§4c): ``pct_of_all_er_visits`` (``proportion``), OASIS's "Percent
ER Ambulatory Care Sensitive Conditions" / 100. OASIS publishes no population
rate for ACSC (catalog B3). It is a plain ratio of two published counts
(DefACSC.html: "[ACSC discharges (or ER visits) / the total number of
discharges (or ER visits)] * 100"), so ``num_er_visits`` is its
``metric_component`` numerator and ``num_er_visits_all_causes`` its
denominator. No ``pooled_rates``: the components say how to pool.

Decisions (the run report lists each as made here):

1. **Years 2002-2025.** OASIS's ER data start in 2002. The ACSC module
   returns 2000 and 2001 too, with 0 ER visits and a percent of 0 on every
   row (not collected: the ER module has no year before 2002), while the
   same responses carry inpatient stays. ``check_not_collected`` proves it
   on every 2000-2001 response, every run; those rows are recorded as read
   and filtered, never served (not as zeros).
2. **The percent** is OASIS's, kept as published / 100, and the helper proves
   percent = 100 x numerator / the ER module's All Causes on every published
   row of every breakdown, payer and SES included (``_acsc.check_percent``;
   a mismatch stops the run). Withheld (``-5``) exactly on 1-4 visits: NULL,
   never recomputed. Where a group had no ER visits at all in a place, OASIS
   shows 0: NULL (the helper's no-visits mask, recorded per year).
3. **The denominator is the ER topics' visits.** On every run the ``all``
   condition's denominators are compared with ``er_visits_by_cause``'s
   all-cause visits (every place, year and demographic; the race-masked
   county-years NULL on both sides, decision 12) and ``er_visits_by_payer``'s
   all-cause visits (every place, year and payer; the payer = 'all' rows
   with its all-payer count), read from their local gold; any difference,
   or missing sibling gold, stops the run (``check_sibling_gold``). Build
   those two topics first.
4. **Payer is a categorical of this topic**, one-way with the demographic
   rows: each payer's percent divides by that payer's own ER visits (proved
   on every row), unlike OASIS's payer *rates*. As in
   ``preventable_hospitalizations``; a separate topic is Shane's call.
5. **SES percents are valid** (proved on every row by the helper) but SES
   rows stay in bronze until the demographics dimension has an SES category.
6. **Conditions nest** (``condition`` ``non_additive``): three groups, each
   exactly the sum of its conditions, adding up exactly to ``all`` (OASIS's
   Total ACSC, never computed). A visit counts in one condition at most.
7. **Race groups only from 2016**: OASIS's ER data records no ethnicity
   before 2016 (the helper's ``check_ethnicity_unrecorded`` proves it for
   every place in 2002-2015 on the ER count). ``race_unknown`` is exactly
   OASIS's unknown-ethnicity cell (proved every run), with its percent.
8. **ICD-10-CM breaks** (October 2015) are the ER data's own, pinned
   (``ICD_SHIFT``, ``ICD_SHIFT_GROUPS``) and caveated; they differ from the
   inpatient ones (OASIS's issues page names the ER diabetes split). The
   all-condition total stays level only for ``all``: by sex it breaks, since
   kidney or urinary infection's fall is mostly women's visits (female above
   male in 138 counties in 2014, 27 in 2016; data-review-claude Fix 1),
   pinned (``SEX_SHIFT``, ``KIDNEY_BY_SEX``, ``FEMALE_ABOVE_MALE_COUNTIES``).
9. **Rows that cannot hold a value are dropped** (Shane, 2026-10-29,
   decisions 1 and 5a: drop a row when no value can exist).
   ``skin_grafts_with_cellulitis`` (defined by inpatient DRG) and
   ``congenital_syphilis`` (a newborn secondary diagnosis) are 0 in every
   row of every year, so they are left out of this topic (``_acsc.REMOVED``,
   not in the ``condition`` enum); ``cervical_cancer`` has no rows from 2016
   (OASIS: no longer an ACSC in ICD-10) and ``pulmonary_tuberculosis`` none
   from 2017 (``_acsc.UNRECORDED_FROM``), both 0 everywhere from then;
   PeachCare's payer rows of 2002-2005 are dropped (OASIS records no
   PeachCare visit before 2006). ``_acsc.build_year`` proves every dropped
   row is 0 and records it as filtered. ``failure_to_thrive`` (0-6 visits a
   year from 2016) keeps its rows.
10. **Other coding moves and reporting gaps**, kept as published and
    caveated with pinned figures: convulsions and epilepsy trade visits in
    2007-2008, cellulitis triples in 2002-2005, diabetes with ketoacidosis
    falls in 2018, nutritional deficiencies grow 27-fold; the COVID-19 drop
    of 2020; 2025's fall, led by ear, nose and throat infections and
    bacterial pneumonia. The county-years whose visits drop for one year are
    ``er_visits_by_cause``'s ``ONE_YEAR_DROPS`` (rechecked here on the
    denominators); the percent moves much less than the counts there.
11. **Pinned figures**: every number the prose quotes is pinned (``PINS``
    and the dicts below) or computed from gold and checked (``facts``).
12. **Race rows where race or ethnicity is mostly unknown** (Shane,
    2026-10-29, decision 3): in a county-year whose race_unknown share of
    all ER visits (the denominator, condition and payer all) is above 20%,
    both counts and the percent of every known race group are NULL, on
    every condition (``_acsc.mask_unknown_race``; measured on all visits, so
    the county-years are er_visits_by_cause's). The rows, the all, sex,
    payer and race_unknown rows stay; Georgia is never masked. The checks
    leave the masked rows out of the sums and hold the mask both ways.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read; each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is a whole number of
copies of rows x measures and every copy agrees with the first. Rows per
response are on the manifest (``files_processed``); every decoded ACSC row
not carried to gold is recorded as filtered with its reason.

Memory: one response is decoded at a time and each year is finished before
the next is read (``_acsc.build_gold``); gold (1,462,080 rows) is exported
a year at a time; the sibling gold is scanned for its all-cause rows only.

Dedup tie-break: a documented no-op. Each (year, place, group, payer,
condition) is built once; ``sort_col`` = ``num_er_visits`` would keep the
published count if a key ever repeated, and the collision guard runs first.

§4b masks: the no-visits mask (a percent of nothing) and the race mask
(decision 12). Percents above 1
cannot occur (count <= denominator is checked); counts are whole and >= 0.

Quality checks authored (§15b): the helper's (percent = count / all causes;
withheld on 1-4 visits and published otherwise; no percent without visits;
count <= all causes; the denominator the same on every condition;
conditions add up to their group and groups to all; one breakdown per row;
no race groups before 2016; race groups, sexes and payers add to all for
both counts; counties add to Georgia (a race group with a masked county is
bounded, and the seven summed exactly, instead); the full grid of each year;
no row of
a condition or payer where none can be recorded; the race mask both ways;
tract_geoid NULL; year >= 2002).

Usage:
    uv run python -m src.etl.health.oasis.preventable_er_visits.transform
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

TOPIC = "preventable_er_visits"
SETTING = ac.ER_VISITS
BRONZE_DIR = ac.ACSC_DIR
GOLD_DIR = Path("data/gold/health/preventable_er_visits")

# OASIS's ER data start in 2002 (decision 1); a new year stops the run until
# the dated prose (2025 is the newest year) is updated.
EXPECTED_YEARS = tuple(range(SETTING.first_year, 2026))
NOT_COLLECTED_YEARS = tuple(range(rt.FIRST_YEAR, SETTING.first_year))  # 2000-2001
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST_YEAR_ADDED = "2026-09-03"  # catalog B3 (OASIS update log)
RACE_FROM = SETTING.race_from

KEY_METRIC = SETTING.pct_col  # pct_of_all_er_visits
COUNT = SETTING.count_col  # num_er_visits
TOTAL = SETTING.total_col  # num_er_visits_all_causes
EVENT = SETTING.event  # "visits"

# The sibling ER topics whose all-cause visits are this topic's denominators
# (decision 3), and the inpatient ACSC sibling.
CAUSE_TOPIC = "er_visits_by_cause"
PAYER_TOPIC = "er_visits_by_payer"
INPATIENT_TOPIC = "preventable_hospitalizations"
CAUSE_GOLD = Path("data/gold/health") / CAUSE_TOPIC
PAYER_GOLD = Path("data/gold/health") / PAYER_TOPIC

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

FULTON, WALKER = "13121", "13295"

# Georgia's totals the prose quotes (percent as a proportion, 4 decimals),
# the catalog's probe (Georgia 2024: 680,529 visits, 16.88%) among them.
PINS: list[dict] = [
    ac.state_pin(2024, **{COUNT: 680_529, TOTAL: 4_030_949, KEY_METRIC: 0.1688}),
    ac.state_pin(2025, **{COUNT: 648_418, TOTAL: 4_066_803, KEY_METRIC: 0.1594}),
    ac.state_pin(2002, **{COUNT: 524_013, TOTAL: 2_663_540, KEY_METRIC: 0.1967}),
    ac.state_pin(2002, "female", **{COUNT: 302_031, KEY_METRIC: 0.2033}),
    ac.county_pin(FULTON, 2024, **{COUNT: 54_967, TOTAL: 338_535, KEY_METRIC: 0.1624}),
    ac.state_pin(
        2024, payer="medicaid", **{COUNT: 205_288, TOTAL: 921_884, KEY_METRIC: 0.2227}
    ),
    ac.state_pin(2024, payer="medicare", **{COUNT: 116_317, KEY_METRIC: 0.1462}),
    ac.state_pin(
        2024, payer="private_insurance", **{COUNT: 209_499, KEY_METRIC: 0.1562}
    ),
    ac.state_pin(2024, condition="asthma", **{COUNT: 41_017}),
    ac.state_pin(
        2024, condition="severe_ear_nose_and_throat_infections", **{COUNT: 216_154}
    ),
]

# The ICD-10-CM switch (October 2015): Georgia ER visits in 2014 (ICD-9-CM)
# and 2017 (ICD-10-CM) of the conditions whose ER series break (they differ
# from the inpatient ones: hypertension does not break here, COPD and
# cellulitis do). OASIS's issues page names the two diabetes ones for ER.
ICD_SHIFT: dict[str, tuple[int, int]] = {
    "kidney_or_urinary_infection": (85_879, 8_966),
    "diabetes_without_complications": (13_480, 1_880),
    "diabetes_with_other_complications": (7_060, 24_706),
    "chronic_obstructive_pulmonary_disease": (21_180, 49_107),
    "cellulitis": (24_293, 42_830),
    "bacterial_pneumonia": (25_142, 33_670),
    "iron_deficiency_anemia": (5_364, 141),
    "vaccine_preventable_conditions": (441, 70),
}
# The groups carry their conditions' breaks; acute and all stay level only
# because breaks offset (Georgia, 2014 and 2017).
ICD_SHIFT_GROUPS: dict[str, tuple[int, int]] = {
    "avoidable_conditions": (75_658, 67_311),
    "acute_conditions": (471_478, 454_596),
    "chronic_conditions": (160_655, 196_875),
    "all": (707_791, 718_782),
}
# Left out of the topic: the definitions cannot count an ER visit (decision 9;
# the helper's _acsc.REMOVED).
# By sex the total breaks too (data-review-claude Fix 1): kidney or urinary
# infection's fall is mostly women's visits, so the female percent of all
# conditions falls and the male rises (Georgia, 2014 and 2017: visits, percent).
SEX_SHIFT: dict[str, dict[int, tuple[int, float]]] = {
    "female": {2014: (422_518, 0.1917), 2017: (404_908, 0.1736)},
    "male": {2014: (285_273, 0.1805), 2017: (313_874, 0.1863)},
}
KIDNEY_BY_SEX: dict[str, tuple[int, int]] = {  # 2014 and 2017 visits
    "female": (74_947, 8_269),
    "male": (10_932, 697),
}
# Counties (of 159) whose female percent of all conditions is above the male
# one, the year before and the first full year of ICD-10-CM; computed in
# `facts` and checked against these.
FEMALE_ABOVE_MALE_COUNTIES = {2014: 138, 2016: 27}
ALWAYS_ZERO = SETTING.removed
# Conditions with no rows from these years (decision 9; _acsc.UNRECORDED_FROM):
# (first year without rows, Georgia's visits the year before).
ZERO_FROM: dict[str, tuple[int, int]] = {
    "cervical_cancer": (2016, 28),
    "pulmonary_tuberculosis": (2017, 19),
}
if {c: y for c, (y, _) in ZERO_FROM.items()} != ac.UNRECORDED_FROM[EVENT]:
    raise ValueError("ZERO_FROM differs from _acsc.UNRECORDED_FROM")
# failure_to_thrive (under age 1) all but vanishes from 2016 (Georgia).
FAILURE_TO_THRIVE = {
    2014: 41,
    2015: 37,
    2016: 6,
    2017: 1,
    2018: 1,
    2019: 0,
    2020: 3,
    2021: 1,
    2022: 2,
    2023: 0,
    2024: 0,
    2025: 0,
}
# Convulsions and epilepsy trade visits in 2007-2008 (Georgia, 2006 and 2008).
SEIZURE_SHIFT = {"convulsions": (26_230, 19_303), "epilepsy": (2_071, 10_843)}
# Cellulitis triples in the ER data's first years (all causes rose 18%).
CELLULITIS_EARLY = {2002: 6_970, 2005: 22_274}
# Diabetes with ketoacidosis or coma falls in 2018 (undocumented).
KETOACIDOSIS = {2017: 1_121, 2018: 753}
# Nutritional deficiencies (primary or secondary diagnosis) grow 27-fold.
NUTRITION = {2002: 39, 2025: 1_065}
# The COVID-19 pandemic: Georgia's preventable ER visits, 2019 and 2020.
COVID_DROP = {2019: 747_273, 2020: 513_414}
# 2025's fall, led by these two (Georgia; pneumonia peaked in 2024).
ENT_FALL = {2024: 216_154, 2025: 188_511}
PNEUMONIA_PEAK = {2023: 35_397, 2024: 48_232, 2025: 38_308}
# Walker County 2007, the largest one-year drop (er_visits_by_cause's
# ONE_YEAR_DROPS): counts fall tenfold, the percent much less.
WALKER_DROP = {2006: (2_708, 15_713), 2007: (204, 1_512), 2008: (2_738, 15_927)}


def _pins() -> list[dict]:
    """Every pinned figure as an ``_acsc.assert_pins`` pin."""
    pins = list(PINS)
    for condition, values in (ICD_SHIFT | ICD_SHIFT_GROUPS).items():
        for year, n in zip((2014, 2017), values, strict=True):
            pins.append(ac.state_pin(year, condition=condition, **{COUNT: n}))
    for condition, (first, before) in ZERO_FROM.items():
        pins.append(ac.state_pin(first - 1, condition=condition, **{COUNT: before}))
    for year, n in FAILURE_TO_THRIVE.items():
        pins.append(ac.state_pin(year, condition="failure_to_thrive", **{COUNT: n}))
    for condition, values in SEIZURE_SHIFT.items():
        for year, n in zip((2006, 2008), values, strict=True):
            pins.append(ac.state_pin(year, condition=condition, **{COUNT: n}))
    for condition, values in (
        ("cellulitis", CELLULITIS_EARLY),
        ("diabetes_with_ketoacidosis_or_coma", KETOACIDOSIS),
        ("nutritional_deficiencies", NUTRITION),
        ("all", COVID_DROP),
        ("severe_ear_nose_and_throat_infections", ENT_FALL),
        ("bacterial_pneumonia", PNEUMONIA_PEAK),
    ):
        for year, n in values.items():
            pins.append(ac.state_pin(year, condition=condition, **{COUNT: n}))
    for sex, by_year in SEX_SHIFT.items():
        for year, (n, pct) in by_year.items():
            pins.append(ac.state_pin(year, sex, **{COUNT: n, KEY_METRIC: pct}))
    for sex, values in KIDNEY_BY_SEX.items():
        for year, n in zip((2014, 2017), values, strict=True):
            pins.append(
                ac.state_pin(
                    year, sex, condition="kidney_or_urinary_infection", **{COUNT: n}
                )
            )
    for year, (n, d) in WALKER_DROP.items():
        pins.append(ac.county_pin(WALKER, year, **{COUNT: n, TOTAL: d}))
    return pins


# =============================================================================
# 4. Pipeline steps
# =============================================================================

ER_MEASURES = {SETTING.measure: COUNT, SETTING.pct_measure: KEY_METRIC}
NOT_COLLECTED_REASON = (
    "er_not_collected_before_2002 (every ER visit count and percent is 0 on "
    "every row; OASIS's ER data start in 2002; checked, never served)"
)


def check_not_collected(manifest: TransformManifest) -> dict:
    """Decision 1: every ACSC response of 2000-2001 carries 0 ER visits and a
    percent of 0, uncoded, on every row (summary rows included), while the
    same responses carry inpatient stays (so the zeros are not a broken
    response). The rows are recorded as read and filtered. Stops otherwise;
    returns the rows checked per year, for the manifest."""
    rules = rt.page_rules(ac.ACSC_DIR, ac.MODULE)
    cols = ER_MEASURES | {ac.DISCHARGES.measure: "_stays"}
    checked = {}
    for year in NOT_COLLECTED_YEARS:
        rows = 0
        stays = 0
        for breakdown in (*ac.BREAKDOWNS, ac.SES_BREAKDOWN):
            for path in rt.response_files(
                ac.ACSC_DIR, ac.MODULE, year, breakdown, ac.SLUG
            ):
                frame, _ = rt.decode_file(
                    path, rules, cols, year=year, fill_dims=["Cause"]
                )
                bad = frame.filter(
                    (pl.col(COUNT) != 0)
                    | pl.col(COUNT).is_null()
                    | (pl.col(KEY_METRIC) != 0)
                    | pl.col(KEY_METRIC).is_null()
                    | pl.col(COUNT + rt.CODE).is_not_null()
                    | pl.col(KEY_METRIC + rt.CODE).is_not_null()
                )
                if bad.height:
                    raise ValueError(
                        f"{path.name}: {bad.height} rows with ER visits or a "
                        f"percent in {year}; the ER data may now start before "
                        f"{SETTING.first_year}: revisit decision 1. {bad.head(5)}"
                    )
                stays += int(
                    frame.filter(
                        (pl.col(rt.GEO) == rt.STATE)
                        & (pl.col("Cause") == ac.TOTAL_LABEL)
                    )["_stays"].max()
                    or 0
                )
                manifest.record_file(
                    Path(f"{year}/{path.name}"),
                    year,
                    f"{breakdown} (ER not collected)",
                    frame.height,
                    list(ER_MEASURES.values()),
                )
                rows += frame.height
        if not stays:
            raise ValueError(f"{year}: the responses carry no inpatient stays either")
        manifest.record_bronze(year, rows)
        manifest.record_filtered(year, rows, NOT_COLLECTED_REASON)
        checked[str(year)] = rows
        gc.collect()
    return checked


def build_gold(manifest: TransformManifest, years: tuple[int, ...]) -> pl.DataFrame:
    """The page's lists checked, 2000-2001 proved empty, then every year read
    and finished one at a time (``_acsc.build_gold``)."""
    manifest.add_note("condition_tree_oasis_labels", ac.check_page_conditions())
    manifest.add_note(
        "condition_groups", {g: list(c) for g, c in SETTING.groups.items()}
    )
    manifest.add_note("payer_lists", ac.check_page_payers(SETTING))
    ac.check_denominator_years(SETTING, years)
    manifest.add_note("er_not_collected_rows_checked", check_not_collected(manifest))
    return ac.build_gold(SETTING, years, manifest)


def _scan(gold_dir: Path, topic: str) -> pl.LazyFrame:
    files = sorted(gold_dir.glob("year=*/*.parquet"))
    if not files:
        raise FileNotFoundError(
            f"{gold_dir}: no gold. This topic checks its denominators against "
            f"{topic}'s gold on every run (decision 3): run "
            f"`uv run python -m src.etl.health.oasis.{topic}.transform` first."
        )
    return pl.scan_parquet(files, hive_partitioning=False)


def _require_same(
    ours: pl.DataFrame, theirs: pl.DataFrame, on: list[str], what: str
) -> int:
    """Stop unless both frames hold the same keys with the same ``_n``, NULL
    on the same rows (the race mask, decision 12)."""
    joined = ours.with_columns(_ours=pl.lit(True)).join(
        theirs.with_columns(_theirs=pl.lit(True)),
        on=on,
        how="full",
        suffix="_sib",
        coalesce=True,
        nulls_equal=True,
    )
    a, b = pl.col("_n"), pl.col("_n_sib")
    bad = joined.filter(
        pl.col("_ours").is_null()
        | pl.col("_theirs").is_null()
        | (a.is_null() != b.is_null())
        | (a != b).fill_null(False)
    )
    if bad.height or ours.height != theirs.height:
        raise ValueError(
            f"{TOTAL} differs from {what} on {bad.height} rows ({ours.height} vs "
            f"{theirs.height}); rebuild the sibling or revisit decision 3. "
            f"{bad.head(5)}"
        )
    return ours.height


def check_sibling_gold(gold: pl.DataFrame) -> dict:
    """Decision 3: the ``all`` condition's denominators equal
    ``er_visits_by_cause``'s all-cause visits for every place, year and
    demographic (NULL on the same race-masked rows), and
    ``er_visits_by_payer``'s for every place, year and payer (its all-payer
    count for payer = 'all'). Returns the rows compared and the cause topic's
    asthma figure the prose quotes."""
    ours = gold.filter(pl.col(ac.CONDITION_COL) == "all")
    cause = (
        _scan(CAUSE_GOLD, CAUSE_TOPIC)
        .filter(pl.col("cause").is_in(["all", "asthma"]))
        .select("year", "county_fips", "demographic", "cause", pl.col(COUNT))
        .collect()
    )
    n_cause = _require_same(
        ours.filter(pl.col(ac.PAYER_COL) == "all").select(
            "year", "county_fips", "demographic", pl.col(TOTAL).alias("_n")
        ),
        cause.filter(pl.col("cause") == "all").select(
            "year", "county_fips", "demographic", pl.col(COUNT).alias("_n")
        ),
        ["year", "county_fips", "demographic"],
        CAUSE_TOPIC,
    )
    by_payer = (
        _scan(PAYER_GOLD, PAYER_TOPIC)
        .filter(pl.col("cause") == "all")
        .select("year", "county_fips", ac.PAYER_COL, COUNT, f"{COUNT}_all_payers")
        .collect()
    )
    # The payer topic has no all row (its decision 13): its all-payer count is.
    payer = pl.concat(
        [
            by_payer.select(
                "year", "county_fips", ac.PAYER_COL, pl.col(COUNT).alias("_n")
            ),
            by_payer.select(
                "year",
                "county_fips",
                pl.lit("all").alias(ac.PAYER_COL),
                pl.col(f"{COUNT}_all_payers").alias("_n"),
            ).unique(),
        ]
    )
    n_payer = _require_same(
        ours.filter(pl.col("demographic") == "all").select(
            "year", "county_fips", ac.PAYER_COL, pl.col(TOTAL).alias("_n")
        ),
        payer,
        ["year", "county_fips", ac.PAYER_COL],
        PAYER_TOPIC,
    )
    asthma = cause.filter(
        (pl.col("cause") == "asthma")
        & pl.col("county_fips").is_null()
        & (pl.col("demographic") == "all")
        & (pl.col("year") == 2024)
    )[COUNT].item()
    return {
        f"{CAUSE_TOPIC}_rows_equal": n_cause,
        f"{PAYER_TOPIC}_rows_equal": n_payer,
        f"{CAUSE_TOPIC}_asthma_georgia_2024": int(asthma),
    }


def _state(gold: pl.DataFrame) -> pl.DataFrame:
    return gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col("demographic") == "all")
        & (pl.col(ac.PAYER_COL) == "all")
    )


def _check_zeros(gold: pl.DataFrame) -> None:
    """Decision 9: the left-out conditions have no rows, and the others none
    from their first year without visits (the helper proved them 0 before
    dropping; the quality checks hold it in gold too)."""
    for condition in ALWAYS_ZERO:
        if gold.filter(pl.col(ac.CONDITION_COL) == condition).height:
            raise ValueError(f"{condition}: rows in gold; revisit _acsc.REMOVED")
    for condition, (first, _) in ZERO_FROM.items():
        if gold.filter(
            (pl.col(ac.CONDITION_COL) == condition) & (pl.col("year") >= first)
        ).height:
            raise ValueError(f"{condition}: rows from {first} in gold")


def _check_drops(gold: pl.DataFrame) -> dict:
    """The county-years whose all-cause visits drop for one year are the ER
    module's pinned ones (``_hospital.ER_ONE_YEAR_DROPS``, the rule
    ``er_visits_by_cause`` checks, run on this topic's denominators). Returns
    each one's percent beside the years either side."""
    counties = gold.filter(
        pl.col("county_fips").is_not_null()
        & (pl.col("demographic") == "all")
        & (pl.col(ac.PAYER_COL) == "all")
        & (pl.col(ac.CONDITION_COL) == "all")
    ).sort("county_fips", "year")
    hosp.check_one_year_drops(counties, TOTAL)
    pct = counties.with_columns(
        before=pl.col(KEY_METRIC).shift(1).over("county_fips"),
        after=pl.col(KEY_METRIC).shift(-1).over("county_fips"),
    )
    out = {}
    for (fips, year), name in hosp.ER_ONE_YEAR_DROPS.items():
        r = pct.filter((pl.col("county_fips") == fips) & (pl.col("year") == year))
        r = r.row(0, named=True)
        out[f"{name} {year}"] = {
            k: (round(r[k], 4) if isinstance(r[k], float) else r[k])
            for k in ("before", KEY_METRIC, "after", COUNT, TOTAL)
        }
    return out


def _female_above_male(gold: pl.DataFrame) -> dict[str, int]:
    """Counties whose female percent of all conditions exceeds the male one,
    by year (Fix 1's flip across the ICD-10-CM switch); stops the run unless
    the quoted years equal ``FEMALE_ABOVE_MALE_COUNTIES``."""
    wide = (
        gold.filter(
            pl.col("county_fips").is_not_null()
            & (pl.col(ac.PAYER_COL) == "all")
            & (pl.col(ac.CONDITION_COL) == "all")
            & pl.col("demographic").is_in(rt.SEX_GROUPS)
        )
        .pivot(on="demographic", index=["year", "county_fips"], values=KEY_METRIC)
        .group_by("year")
        .agg((pl.col("female") > pl.col("male")).sum().alias("n"))
        .sort("year")
    )
    found = {int(y): int(n) for y, n in wide.iter_rows()}
    for year, n in FEMALE_ABOVE_MALE_COUNTIES.items():
        if found[year] != n:
            raise ValueError(
                f"{year}: female above male in {found[year]} counties, not {n}"
            )
    return {str(y): n for y, n in found.items()}


def facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest."""
    ac.assert_pins(gold, _pins(), SETTING)
    _check_zeros(gold)
    # The no-visits mask: the manifest's total is exactly the gold rows with
    # no ER visits at all.
    masked = ac.no_events_masked(manifest, SETTING)
    no_visits = gold.filter(pl.col(TOTAL) == 0)
    if no_visits.height != masked or no_visits[KEY_METRIC].null_count() != masked:
        raise ValueError(f"no-visits mask: manifest {masked}, gold {no_visits.height}")
    by_slice = no_visits.with_columns(
        pl.when(pl.col(ac.PAYER_COL) != "all")
        .then(pl.col(ac.PAYER_COL))
        .otherwise(pl.col("demographic"))
        .alias("slice")
    )
    # PeachCare: the first year Georgia has any ER visit (its 0s before are
    # place-years with no visits at all, NULL by the mask).
    peach = gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col(ac.PAYER_COL) == "peachcare")
        & (pl.col(ac.CONDITION_COL) == "all")
    )
    peach_first = int(peach.filter(pl.col(TOTAL) > 0)["year"].min())
    # Unknown ethnicity: its visits' ACSC share against all visits' (Georgia).
    state_rows = gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col(ac.PAYER_COL) == "all")
        & (pl.col(ac.CONDITION_COL) == "all")
        & (pl.col("year") >= RACE_FROM)
        & (pl.col("demographic") == rt.RACE_UNKNOWN)
    )
    unknown_pct = {
        str(y): round(p, 4)
        for y, p in state_rows.select("year", KEY_METRIC).sort("year").iter_rows()
    }
    newest = EXPECTED_YEARS[-1] - 1  # 2024, the year the prose compares
    if unknown_pct[str(newest)] <= PINS[0][KEY_METRIC]:
        raise ValueError("unknown-ethnicity visits are no longer more often ACSC")
    # Highest and lowest county percent (counties with 1,000+ ER visits).
    county_all = gold.filter(
        pl.col("county_fips").is_not_null()
        & (pl.col("demographic") == "all")
        & (pl.col(ac.PAYER_COL) == "all")
        & (pl.col(ac.CONDITION_COL) == "all")
        & (pl.col(TOTAL) >= 1000)
    )
    top = hosp.top_row(county_all, KEY_METRIC, ("year", "county_fips"))
    low = hosp.top_row(
        county_all, KEY_METRIC, ("year", "county_fips"), descending=False
    )
    state = _state(gold).filter(pl.col(ac.CONDITION_COL) == "all").sort("year")
    out = {
        "no_visits_masked": masked,
        "no_visits_masked_by_slice": dict(
            sorted(by_slice.group_by("slice").len().iter_rows())
        ),
        "peachcare_first_year_with_visits": peach_first,
        **ac.ethnicity_facts(gold, SETTING),
        "race_unknown_pct_by_year": unknown_pct,
        "georgia_pct_by_year": {
            str(y): round(p, 4) for y, p in state.select("year", KEY_METRIC).iter_rows()
        },
        "highest_county_pct": {
            k: top[k] for k in ("year", "county_fips", KEY_METRIC, COUNT, TOTAL)
        },
        "lowest_county_pct": {
            k: low[k] for k in ("year", "county_fips", KEY_METRIC, COUNT, TOTAL)
        },
        "one_year_drops_pct": _check_drops(gold),
        "female_above_male_counties": _female_above_male(gold),
    }
    manifest.add_note("prose_facts", out)
    return out


def served_facts(gold: pl.DataFrame) -> dict:
    """Figures the prose quotes about the served (race-masked) gold, and the
    sibling-gold check (decision 3), which compares served rows."""
    # Withheld percents among rows with preventable ER visits.
    with_visits = gold.filter(pl.col(COUNT) > 0)
    return {
        "rows_with_visits": with_visits.height,
        "rows_with_visits_withheld": with_visits[KEY_METRIC].null_count(),
        "sibling_gold": check_sibling_gold(gold),
    }


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Preventable ER Visits (OASIS Ambulatory Care Sensitive Conditions)"
SUMMARY = (
    "Share of emergency room visits not ending in admission that are for "
    "preventable (ambulatory care sensitive) conditions, by condition, sex, payer "
    f"and race (from {RACE_FROM}), Georgia and its counties, {YEARS_TEXT} (DPH "
    "OASIS)."
)

# What a visit is (OASIS's DefMorb.html and DefACSC.html; er_visits_by_cause's
# decision 2): the ER counterpart of _hospital.COVERAGE_SENTENCE.
COVERAGE_SENTENCE = (
    "An ER visit is one visit to the emergency room of a non-federal hospital in "
    "Georgia by a Georgia resident, by county of residence, that did not end in "
    "an inpatient admission: OASIS counts an ER patient who is admitted as a "
    "hospital discharge and keeps the two mutually exclusive, so a preventable "
    f"ER visit that ends in admission is a stay in {INPATIENT_TOPIC}, never a "
    "visit here. A person who visits twice counts twice; visits to other "
    "states' hospitals are not counted."
)

LIMITATIONS_LEAD = (
    "OASIS's percent of emergency room visits that are for a preventable "
    "(ambulatory care sensitive) condition, among ER visits not ending in "
    "admission: not a rate per resident, and not comparable with "
    f"{INPATIENT_TOPIC}' percent of stays (admitted visits are there). "
    "Conditions nest: never add them. The 2015 ICD-10-CM switch breaks several "
    "conditions (two end) and the totals by sex. "
    f"Race groups start in {RACE_FROM} (NULL above 20% unknown). OASIS "
    "withholds the percent on 1-4 visits (NULL)."
)

ER_LIST_SENTENCE = (
    "OASIS says the list is primarily intended for inpatient data and applies "
    f"it to ER visits as well ({ac.DEFINITIONS_URL})."
)


def description_text() -> str:
    return (
        "Emergency room visits of Georgia residents that did not end in an "
        "inpatient admission, for ambulatory care sensitive conditions "
        "(preventable ER visits): conditions such as ear, nose and throat "
        "infections, dental conditions, kidney or urinary infections, asthma, "
        "dehydration or diabetes that timely outpatient care can often prevent "
        "or treat, in Georgia DPH OASIS's list of "
        f"{len(ac.CONDITIONS)} conditions in {len(ac.GROUPS)} groups (avoidable, "
        f"acute, chronic; {len(SETTING.conditions)} served here: two cannot count "
        "an ER visit). Key metric: OASIS's percent of all the group's ER "
        "visits that are for the condition, as a proportion, with the "
        "condition's visits and all ER visits beside it. Georgia and each of "
        f"its 159 counties, {YEARS_TEXT}, overall, by sex and by primary payer, "
        f"and by race and ethnicity from {RACE_FROM}. A visit is one ER visit at "
        "a Georgia non-federal hospital, by the patient's county of residence: "
        "a person who visits twice counts twice. A visit that ends in admission "
        f"is counted only as an inpatient stay ({INPATIENT_TOPIC}). OASIS "
        f"publishes no population rate for these conditions. {CAUSE_TOPIC} "
        "counts the same visits by cause (its all-cause count is this topic's "
        "denominator): never add across the two."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut,
    back to the last full stop), so the lead must end before character 500."""
    if len(LIMITATIONS_LEAD) >= 500:
        raise ValueError(f"LIMITATIONS_LEAD is {len(LIMITATIONS_LEAD)} characters")
    shift = "; ".join(
        f"{c} {a:,} in 2014 and {b:,} in 2017" for c, (a, b) in ICD_SHIFT.items()
    )
    groups = ", ".join(
        f"{'all conditions' if c == 'all' else c} {a:,} and {b:,}"
        for c, (a, b) in ICD_SHIFT_GROUPS.items()
    )
    zeros = "; ".join(
        f"{c} ({before:,} visits in {first - 1}; no rows from {first})"
        for c, (first, before) in ZERO_FROM.items()
    )
    ftt = FAILURE_TO_THRIVE
    ftt_after = [n for y, n in ftt.items() if y >= 2017]
    conv, epi = SEIZURE_SHIFT["convulsions"], SEIZURE_SHIFT["epilepsy"]
    eth = f["county_unknown_share_max"]
    withheld = f["rows_with_visits_withheld"] / f["rows_with_visits"]
    newest = EXPECTED_YEARS[-1]
    p24, p25 = PINS[0], PINS[1]
    unknown_24 = f["race_unknown_pct_by_year"][str(newest - 1)]
    walker = f["one_year_drops_pct"][f"Walker {2007}"]
    w06, w07, w08 = (WALKER_DROP[y] for y in (2006, 2007, 2008))
    sib_asthma = f["sibling_gold"][f"{CAUSE_TOPIC}_asthma_georgia_2024"]
    kf, km = KIDNEY_BY_SEX["female"], KIDNEY_BY_SEX["male"]
    sf, sm = SEX_SHIFT["female"], SEX_SHIFT["male"]
    fam = FEMALE_ABOVE_MALE_COUNTIES
    return (
        f"{LIMITATIONS_LEAD} {ac.LIST_SENTENCE} {ER_LIST_SENTENCE} OASIS's ACSC "
        f"module also returns {NOT_COLLECTED_YEARS[0]} and {NOT_COLLECTED_YEARS[-1]}, "
        "with no ER visit in any row (its ER data start in "
        f"{SETTING.first_year}): those years are left out, not served as zeros. "
        "The percent "
        "divides by all of the group's ER visits (every cause, injuries "
        "included), so it shows how much of a place's ER use is for these "
        "conditions: a place with many injury visits shows a lower percent for "
        "the same preventable visits. It is not comparable with "
        f"{INPATIENT_TOPIC}' percent, which divides by inpatient stays (births "
        "and surgery included); the two never count the same event. A visit "
        "counts in one condition at most (OASIS reports the first one found). "
        f"{COVERAGE_SENTENCE} {withheld:.0%} of rows with at least one "
        "preventable visit have no percent (1-4 visits, mostly small counties, "
        "groups and conditions). Where a group had no ER visits at all in a "
        f"place ({TOTAL} 0) the percent is NULL: OASIS shows 0, but a percent of "
        f"nothing is undefined (our mask, {f['no_visits_masked']:,} rows). "
        "ICD-9-CM codes until September 2015 and ICD-10-CM from October 2015, "
        f"2015 mixing both: Georgia's {shift}. OASIS's issues page names the ER "
        "diabetes split (overall diabetes in trend). kidney_or_urinary_infection's "
        "ICD-10-CM codes (N10-N12) leave out the unspecified urinary tract "
        "infection its ICD-9-CM codes included (599.0; our reading of the fall). "
        "The groups carry their "
        f"conditions' breaks: {groups}; acute_conditions and the total stay level "
        "only because breaks offset (our reading). By sex the total does not stay "
        "level: kidney_or_urinary_infection's fall is mostly women's visits "
        f"({kf[0]:,} female and {km[0]:,} male in 2014; {kf[1]:,} and {km[1]:,} in "
        "2017), so the female percent of all conditions falls from "
        f"{sf[2014][1]:.2%} (2014) to {sf[2017][1]:.2%} (2017) while the male "
        f"rises from {sm[2014][1]:.2%} to {sm[2017][1]:.2%}, and female, above "
        f"male in {fam[2014]} of 159 counties in 2014, is above it in {fam[2016]} "
        "in 2016 (our reading: coding, not a change in illness). "
        f"OASIS's list has {len(ac.CONDITIONS)} conditions; "
        f"{' and '.join(ALWAYS_ZERO)} are left out of this topic: OASIS "
        "defines the first by inpatient DRG and the second as a newborn's "
        "secondary diagnosis, so no ER visit can carry them (0 in every row of "
        "every year; our reading). Two more fall to 0 in every place and have "
        f"no rows from then (dropped, not served as zeros): {zeros}. OASIS says "
        "cervical cancer is no longer an ACSC in ICD-10; pulmonary tuberculosis "
        "has ICD-10-CM codes, but no visit carries OASIS's definition. "
        "failure_to_thrive (under age 1) falls from "
        f"{ftt[2014]} visits in 2014 and {ftt[2015]} in 2015 to {ftt[2016]} in "
        f"2016 and {min(ftt_after)}-{max(ftt_after)} a year since; its 0s are "
        "true counts under OASIS's definition, which rarely captures failure to "
        "thrive in ICD-10-CM codes (our reading): they do not mean the "
        "condition went away. Other coding moves "
        "(our reading, kept as published): convulsions and epilepsy trade visits "
        f"in 2007-2008 (convulsions {conv[0]:,} in 2006, {conv[1]:,} in 2008; "
        f"epilepsy {epi[0]:,} and {epi[1]:,}); cellulitis grew from "
        f"{CELLULITIS_EARLY[2002]:,} visits (2002) to {CELLULITIS_EARLY[2005]:,} "
        "(2005); diabetes_with_ketoacidosis_or_coma fell from "
        f"{KETOACIDOSIS[2017]:,} (2017) to {KETOACIDOSIS[2018]:,} (2018), "
        "undocumented; nutritional_deficiencies, which count secondary "
        f"diagnoses too, grew from {NUTRITION[2002]:,} (2002) to "
        f"{NUTRITION[2025]:,} (2025). Georgia's preventable ER visits fell from "
        f"{COVID_DROP[2019]:,} in 2019 to {COVID_DROP[2020]:,} in 2020 (the "
        f"COVID-19 pandemic). In {newest}, the newest year, they fell to "
        f"{p25[COUNT]:,} ({p25[KEY_METRIC]:.2%} of all ER visits) from "
        f"{p24[COUNT]:,} ({p24[KEY_METRIC]:.2%}) in {newest - 1}, led by severe "
        f"ear, nose and throat infections ({ENT_FALL[2024]:,} to "
        f"{ENT_FALL[2025]:,}) and bacterial pneumonia ({PNEUMONIA_PEAK[2025]:,}, "
        f"after a {newest - 1} peak of {PNEUMONIA_PEAK[2024]:,} against "
        f"{PNEUMONIA_PEAK[2023]:,} in {newest - 2}); OASIS documents no reason. "
        f"The all-cause visits are {CAUSE_TOPIC}'s (checked every run), so its "
        f"{len(hosp.ER_ONE_YEAR_DROPS)} county-years whose visits drop for one "
        "year (missing hospital records, our reading) are here too; the counts "
        "drop but the percent moves much less (Walker 2007: "
        f"{w07[0]:,} of {w07[1]:,} visits, {walker[KEY_METRIC]:.1%}, against "
        f"{w06[0]:,} of {w06[1]:,} in 2006 and {w08[0]:,} of {w08[1]:,} in 2008, "
        f"{walker['before']:.1%} and {walker['after']:.1%}). OASIS's ER data "
        f"records no ethnicity before {RACE_FROM}; from {RACE_FROM}, "
        f"{f['georgia_unknown_share_min']:.1%} to {f['georgia_unknown_share_max']:.1%} "
        "of Georgia's preventable ER visits a year are race_unknown (unknown "
        f"ethnicity), up to {eth['share']:.0%} of a county's in a year, and "
        f"visits of unknown ethnicity are more often preventable ({unknown_24:.1%} "
        f"in {newest - 1}, against {p24[KEY_METRIC]:.1%} for all), so the race "
        "groups' percents may run low (our reading). race_unknown, all minus the "
        "seven race groups (our calculation, both counts), is in every row "
        "OASIS's own unknown-ethnicity group, since OASIS records no "
        "non-Hispanic visit of unknown race; its percent is OASIS's. "
        f"{race_mask_sentence(f)} "
        f"{ac.RACE_SENTENCE} A payer's percent divides by that payer's own ER "
        f"visits. {pay.CODING_CAUTION} PeachCare has no rows before "
        f"{f['peachcare_first_year_with_visits']} (no visit recorded it, so no "
        "value can exist). "
        "OASIS's payer and race breakdowns are never crossed. "
        f"{ac.SES_SENTENCE} {ac.ISSUES_SENTENCE} The conditions are defined "
        f"differently from {CAUSE_TOPIC}'s causes: Georgia's asthma visits in "
        f"2024 are {PINS[8][COUNT]:,} here and {sib_asthma:,} there. "
        f"{newest} was added to OASIS on {NEWEST_YEAR_ADDED}; OASIS marks no year "
        f"provisional. {hosp.counties_add_up_sentence(RACE_FROM)} tract_geoid "
        "is always NULL."
    )


def race_mask_sentence(f: dict) -> str:
    """Decision 12 (after the cut): the ACSC sentence and its figures."""
    m = f["race_mask"]
    return (
        f"{ac.RACE_MASK_SENTENCE.format(events=EVENT)} It applies to "
        f"{m['place_years']:,} county-years ({m['counties']} counties, never "
        f"Georgia), the same as {CAUSE_TOPIC}'s."
    )


USAGE = (
    "Look up a condition or group in a place and year, or follow it over time, "
    f"with {KEY_METRIC}. Pin demographic = 'all', payer = 'all' and condition = "
    f"'all' for totals; race groups exist from {RACE_FROM}, and payer rows only "
    "with demographic = 'all'. Combine places, years or groups within one "
    f"condition as SUM({COUNT}) / SUM({TOTAL}), never an average of percents. "
    f"{ac.RACE_POOL_SENTENCE} "
    f"Conditions nest, so never sum {COUNT} across groups and conditions "
    f"together, and never sum {TOTAL} across conditions. Compare places with "
    "care: the percent also moves with everything else that brings a place's "
    "residents to the ER (injuries). Avoid trends across 2015-2016 for the "
    "conditions and groups the ICD-10-CM switch broke, and for the male and "
    "female rows of any condition (limitations). These are "
    "ER visits that did not end in admission, not people; never compare or "
    f"add them with {INPATIENT_TOPIC}' stays. {CAUSE_TOPIC} counts the same "
    "visits by cause: never add figures across the two. Read directly with "
    "DuckDB over Parquet."
)

# The helper's percent wording is inpatient-only (hospital use, residents
# hospitalized); the ER wording replaces it, and a helper change stops the run.
_PCT_SHORT = "Share of all hospital visits that are for a preventable condition"
_PCT_INPATIENT = (
    "It measures how much of the group's hospital use is preventable, not how "
    "many residents are hospitalized: there is no population rate."
)
_PCT_ER = (
    "It measures how much of the group's ER use (visits not ending in "
    "admission) is for a preventable condition, not how many residents visit "
    f"the ER: there is no population rate. Not comparable with {INPATIENT_TOPIC}' "
    "percent, which divides by inpatient stays."
)


def _replace(text: str, old: str, new: str, where: str) -> str:
    if old not in text:
        raise ValueError(f"{where}: the helper's wording changed; revisit the ER text")
    return text.replace(old, new)


def percent_column_er(f: dict, codes: dict[str, int]) -> dict:
    """``_acsc.percent_column`` with the ER wording."""
    p24 = PINS[0]
    top = f["highest_county_pct"]
    col = ac.percent_column(
        SETTING,
        label="Percent of All ER Visits",
        codes=codes,
        masked=f["no_visits_masked"],
        example=(
            f"Georgia {2024}, all conditions: {p24[KEY_METRIC]} "
            f"({p24[COUNT]:,} of {p24[TOTAL]:,} ER visits); the highest county "
            f"figure (1,000+ visits) is {top[KEY_METRIC]:.4f} (county "
            f"{top['county_fips']}, {top['year']}), preserved as published."
        ),
        race_mask=f["race_mask"],
    )
    if col["short_description"] != _PCT_SHORT:
        raise ValueError("percent short_description changed; revisit the ER text")
    col["short_description"] = (
        "Share of ER visits (not ending in admission) that are for a preventable "
        "condition"
    )
    col["description"] = _replace(
        col["description"], _PCT_INPATIENT, _PCT_ER, "percent description"
    )
    return col


def total_column_er(f: dict) -> dict:
    """``_acsc.total_column`` naming the ER module and the run's sibling check."""
    col = ac.total_column(SETTING, CAUSE_TOPIC, PAYER_TOPIC, race_mask=f["race_mask"])
    col["description"] = (
        _replace(
            col["description"],
            f"from its {SETTING.denominator_module} module (the same figures",
            "from its ER module (visits not ending in admission; the same figures",
            "total description",
        )
        + " The transform checks the equality on every run."
    )
    col["label"] = "All ER Visits"
    return col


def column_specs(f: dict, codes: dict[str, int]) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    condition = ac.condition_column(SETTING)
    zeros = ", ".join(f"{c} from {first}" for c, (first, _) in ZERO_FROM.items())
    # The shared gloss says "stays"; an ER visit is not one.
    condition["description"] = _replace(
        condition["description"],
        "excluding stays with a secondary diagnosis",
        "excluding visits with a secondary diagnosis",
        "condition description",
    )
    condition["description"] += (
        f" This ER topic leaves out {' and '.join(ALWAYS_ZERO)} (an inpatient "
        "DRG; a newborn's secondary diagnosis: no ER visit can carry them) and "
        f"has no rows of {zeros} (the ICD-10-CM switch; dropped, not served as "
        "zeros); failure_to_thrive has 0-6 visits a year from 2016 "
        "(limitations)."
    )
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2024,
            "description": (
                f"Calendar year of the visit, {YEARS_TEXT} (OASIS's ER data start "
                f"in {SETTING.first_year})."
            ),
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
        percent_column_er(f, codes),
        ac.count_column(
            SETTING,
            "Emergency room visits not ending in admission for an ambulatory care "
            "sensitive condition, by principal diagnosis unless the condition's "
            "definition says otherwise; a person who visits twice counts twice.",
            race_mask=f["race_mask"],
        )
        | {"label": "Preventable ER Visits"},
        total_column_er(f),
    ]


# =============================================================================
# 6. Quality checks (§15b)
# =============================================================================


def quality_checks() -> list[dict]:
    """The helper's checks (the left-out and dropped conditions, PeachCare's
    early payer rows, the grid of each year and the race mask included)."""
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
            f"{rt.SOURCE}, Ambulatory Care Sensitive Conditions (ACSC ER visits "
            "and Percent ER Ambulatory Care Sensitive Conditions) and Emergency "
            "Room Visits (All Causes, the denominator); Georgia Hospital "
            "Association billing data"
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
        pooled_min_count=rt.pooled_min_count("ER visits", "percents"),
        non_additive=[ac.condition_non_additive(SETTING)],
        search_aliases={
            "en": [
                "avoidable ER visits",
                "unnecessary ER visits",
                "emergency room overuse",
                "non-urgent ER visits",
                "ACSC",
                "dental ER visits",
                "ER instead of doctor",
                "asthma ER visits",
                "uninsured ER use",
                "medicaid ER visits",
            ],
            "es": [
                "urgencias evitables",
                "visitas innecesarias a emergencias",
                "uso excesivo de urgencias",
                "urgencias dentales",
                "urgencias sin médico",
                "urgencias por asma",
                "urgencias sin seguro",
                "urgencias medicaid",
                "ACSC",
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
    # The no-visits mask (no percent without visits) ran in the helper's year
    # build and is on the manifest. The race mask (decision 12) follows the
    # pins and the no-visits proof, which read the published counts; the
    # sibling check compares the served rows (both sides masked alike).
    f = facts(combined, manifest)
    codes = ac.percent_codes(manifest, SETTING)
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

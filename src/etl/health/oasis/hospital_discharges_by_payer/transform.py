"""Transform OASIS hospital discharges by payer into hospital_discharges_by_payer.

Each payer's share of inpatient hospital stays (discharges) of Georgia
residents, by the primary payer the hospital recorded (Medicaid, Medicare,
private insurance, self-pay, PeachCare, all other payers, unknown) and by
principal diagnosis in OASIS's Detailed cause list (nested: 15 groups and the
68 causes listed under them, plus all causes), for Georgia and its 159
counties, 2000-2025: the payer's share of the stays (key metric, our
calculation), the payer's stays and all stays of the place, year and cause.

Bronze: the shared directory ``data/bronze/health/oasis/dtt_discharge`` (the
Discharge module's GetData responses: the ``detailed`` cause batches of the
``payer`` requests, and of the ``none`` requests for a cross-check), this
topic's ``bronze:`` field. The OASIS payer helper
``src/etl/health/oasis/_payer.py`` (new with this topic, for the ER and births
payer topics too) does the reading (through ``_rate_topic``'s public
decoder), the payer and cause mapping, every summary-row and partition
cross-check, the share and the gold finish; ``_hospital.py`` supplies the
hospital Detailed cause tree, glosses and hospital prose (both shared with
``hospital_discharges_by_cause``; neither is edited here). This file supplies
the pins, facts, prose and the discharge-specific quality checks.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
family 1, "hospital discharge (principal diagnosis)", the payer rows of which
go in this ``..._by_payer`` topic, decided by Shane 2026-10-27): the payer's
share, the payer's stays and all stays measure the same event, the stay; the
two counts are the share's numerator and denominator. OASIS's payer "rates"
are not served (each divides by the whole place's population: invalid), nor
are the deduplicated measures, significance flags and percents.

Key metric (§4c; decided by Shane 2026-10-27, binding): ``pct_of_discharges``
(``proportion``) = ``num_discharges`` / ``num_discharges_all_payers``, the
payer's stays over all stays of the same place, year and cause, with both
counts as its ``metric_component`` numerator and denominator. The
denominator includes unknown payer, so the payers' shares add to 1; a zero
denominator gives NULL. There is no ``all`` payer row (decision 11).

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (OASIS starts in
   1999), pinned as ``EXPECTED_YEARS``; 2025 was added on 2026-09-03.
2. **Grain:** place x year x cause x payer. ``cause`` is the hospital
   Detailed list with the cause topic's codes (``_hospital``), ``non_additive``
   (it nests); ``payer`` has no total (decision 11) and is additive for
   ``num_discharges`` (the payers add up to ``num_discharges_all_payers``,
   checked exactly on every row of every response) but not for
   ``num_discharges_all_payers``, which repeats on every payer row
   (``non_additive`` scoped to it). No ``demographic`` column: payer is never
   crossed with race or sex (one request per breakdown).
3. **The payer list is pinned** (``_payer.PAYER_CODES``): the page's
   ``payor.json``, every request and every response carry the same eight
   labels in every year 2000-2025; any other label stops the run. Gold codes:
   medicaid, medicare, private_insurance, self_pay, peachcare, other,
   unknown (OASIS's All Payors is the denominator column, decision 11).
4. **OASIS never suppresses a payer count** (0 coded or NULL counts in
   3,352,986 decoded cells; ``_payer.check_counts`` stops otherwise), so the
   share undoes no suppression and the counts are never NULL.
5. **The denominator is the cause topic's counts:** OASIS's ``All Payors``
   row equals the ``none`` response (hospital_discharges_by_cause's source)
   for every place, year and cause, checked on every run. Never add across
   the two topics (description, usage, limitations).
6. **Payer category changes, pinned and caveated (kept as published):** in
   2006 Medicaid falls and private insurance rises for one year; in 2007 all
   other payers jump and unknown falls; unknown is under 0.4% of Georgia's
   stays from 2012. PeachCare has no stay in any place before 2006, then
   1,329 in 2006, 270 in 2007 and 67-183 a year after: its rows of 2000-2005
   are dropped (Shane, 2026-10-29, decision 5a: drop a row when no value can
   exist; ``_payer.peachcare_rules``), proved to be 0 and recorded as
   filtered. ``lack_of_oxygen_to_the_fetus`` (P20-P21, not in ICD-10-CM) has
   no rows from 2016 for the same reason (decision 1;
   ``_hospital.no_icd10cm_rules``).
7. **No rate columns** (OASIS's payer rates are invalid) and no population.
8. **NULL share only where the place had no stays for the cause** (all payer
   rows of the place, year and cause): a share of nothing is undefined.
9. **Pinned figures**: every number the prose quotes is pinned (``PINS``) or
   computed from gold and checked (``facts``).
10. **County payer-coding blocks** (data-review-claude Fix 1): in 43
    county-years one payer takes a block of a county's stays and then drops
    back (Dougherty 2016: Medicare 3.0%, all other payers 81.8%), probably
    one hospital's coding. Kept as published (no mask); the screened set is
    pinned (``CODING_BLOCKS``, ``coding_blocks``; the screen is
    ``_payer``'s, shared by every payer topic) and named in ``limitations``,
    with a short clause inside Data Talk's cut.
11. **No ``all`` payer row** (Shane, 2026-10-29, decision 5b): its share was
    always 1 and its count is ``num_discharges_all_payers``, already on every
    payer row, so payer has no total (``_payer.read_year`` drops it, recorded
    as filtered). The checks that payers add to the total use that column.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read; each response goes through the shared decoder (``_dtt.decode``
via ``_rate_topic.decode_file``), which raises unless the value count is
exactly rows x measures. Rows per response are on the manifest
(``files_processed``); every decoded row not carried to gold (OASIS's summary
rows) is recorded as filtered with its reason.

Memory: one response is decoded at a time and each year is finished before
the next is read (``_payer.build_gold``); gold is exported a year at a time.
Measured 2026-10-28: about 2 minutes, peak resident memory 2.3 GB.

Dedup tie-break: a documented no-op. Each (year, place, cause, payer) is built
once from one response row; ``sort_col`` = ``num_discharges`` would keep the
published count if a key ever repeated, and the collision guard runs first.

§4b masks: none. Counts are whole and >= 0 and the share is in [0, 1] by
construction (count <= all-payer count, checked).

Quality checks authored (§15b): the share formula; NULL share exactly on a
zero denominator; no total row; the denominator the same on every payer
row; the payers add to it (counts, every payer of the year present) and to
1 (shares); count <= all-payer count; counties add to Georgia; the cause
hierarchy per payer; the full grid of each year; no peachcare row before
2006 and no lack_of_oxygen_to_the_fetus row from 2016; covid_19 0 before
2020; tract_geoid NULL; year >= 2000.

Usage:
    uv run python -m src.etl.health.oasis.hospital_discharges_by_payer.transform
"""

from __future__ import annotations

import gc
import logging
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _hospital as hosp
from src.etl.health.oasis import _payer as pay
from src.etl.health.oasis import _rate_topic as rt
from src.utils.crosswalks import load_counties_dimension
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "hospital_discharges_by_payer"
RATE_TOPIC_NAME = "hospital_discharges_by_cause"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_discharge"
GOLD_DIR = Path("data/gold/health/hospital_discharges_by_payer")

# Every year bronze holds from 2000 on; a new year stops the run until the
# dated prose (2025 is the newest year) is updated.
EXPECTED_YEARS = tuple(range(2000, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST_YEAR_ADDED = "2026-09-03"  # catalog B3 (OASIS update log)

MEASURE = pay.PayerMeasure(
    count=hosp.DISCHARGE_MEASURES.count,  # "Hospital Discharges"
    count_col=hosp.DISCHARGE_MEASURES.count_col,  # "num_discharges"
    share_col="pct_of_discharges",
)
KEY_METRIC = MEASURE.share_col
COUNT = MEASURE.count_col
TOTAL = MEASURE.total_col  # "num_discharges_all_payers"
EVENT = "stays"  # the plural noun the shared prose uses

# The hospital Detailed list, the cause topic's codes (decision 2).
CAUSES = hosp.hospital_detailed_causes()
NUM_GROUPS = len(CAUSES.groups)  # 15
NUM_CHILDREN = len(CAUSES.listed_codes)  # 68
NUM_CAUSES = len(CAUSES.codes)  # 84, all included
PAYER_TOPIC = pay.PayerTopic(
    module="discharge",
    bronze_dir=BRONZE_DIR,
    measure=MEASURE,
    causes=CAUSES,
    # Decisions 1 and 5a: rows that cannot hold a value.
    drop=(
        *pay.peachcare_rules(EXPECTED_YEARS),
        *hosp.no_icd10cm_rules(EXPECTED_YEARS),
    ),
)

# =============================================================================
# 2. Gold schema
# =============================================================================

METRIC_COLUMNS = PAYER_TOPIC.metric_columns  # share, count, all-payer count
STANDARD_COLUMNS = PAYER_TOPIC.standard_columns
TARGET_TYPES = PAYER_TOPIC.target_types
NATURAL_KEYS = PAYER_TOPIC.natural_keys
NUM_PLACES = 160  # Georgia + 159 counties
ROWS_BY_YEAR = {y: PAYER_TOPIC.rows_in(y, NUM_PLACES) for y in EXPECTED_YEARS}

# =============================================================================
# 3. Pinned figures (Georgia, all causes, unless a FIPS is given)
# =============================================================================

# Georgia's stays by payer in 2024, the year the description quotes.
STATE_2024 = {
    "all": 1_105_975,
    "medicaid": 185_973,
    "medicare": 451_460,
    "private_insurance": 336_469,
    "self_pay": 85_164,
    "peachcare": 85,
    "other": 45_042,
    "unknown": 1_782,
}
# PeachCare (decision 6): no rows before 2006, then these stays.
PEACHCARE_FROM = pay.PEACHCARE_RECORDED_FROM
PEACHCARE_STAYS = {2006: 1_329, 2007: 270}
# The coding shifts the prose names (Georgia stays).
SHIFTS = {
    ("medicaid", 2005): 244_112,
    ("medicaid", 2006): 224_806,
    ("medicaid", 2007): 247_788,
    ("private_insurance", 2005): 340_658,
    ("private_insurance", 2006): 369_835,
    ("private_insurance", 2007): 343_558,
    ("other", 2006): 19_347,
    ("other", 2007): 48_117,
    ("unknown", 2006): 18_337,
    ("unknown", 2007): 6_031,
    ("other", 2015): 62_668,
    ("other", 2016): 75_632,
    ("other", 2017): 55_148,
    ("other", 2022): 64_276,
    ("other", 2023): 44_405,
    ("private_insurance", 2022): 269_336,
    ("private_insurance", 2023): 300_354,
    ("medicaid", 2023): 210_111,
}
# Unknown payer is small from this year on (facts check the bound).
UNKNOWN_SMALL_FROM = 2012
UNKNOWN_SMALL_MAX = 0.004

# OASIS defines lack_of_oxygen_to_the_fetus as P20-P21, codes ICD-10-CM does
# not have: 0 in every place from 2016 (as in the cause topic).
NO_ICD10CM_CAUSE = hosp.NO_ICD10CM_CAUSE

# County-years where one payer takes a block of a county's stays and then
# drops back, probably one hospital's payer coding (data-review-claude Fix 1;
# kept as published, no mask). Screen, on cause = 'all': a payer's share more
# than SCREEN_POINTS from that county's own median share over the years, with
# at least SCREEN_MIN_STAYS stays. The set is pinned (facts): a re-pull that
# changes it stops the run until the set and the prose are updated.
SCREEN_POINTS = 0.25
SCREEN_MIN_STAYS = 300
CODING_BLOCKS: dict[int, tuple[str, ...]] = {
    2003: ("Miller",),
    2007: ("Chattahoochee", "Dougherty", "Lee", "Stewart", "Washington"),
    2008: ("Washington",),
    2009: ("Stewart",),
    2010: ("Washington",),
    2011: ("Sumter",),
    2012: ("Houston", "Sumter"),
    2013: ("Murray", "Pickens", "Sumter", "Whitfield"),
    2014: ("Sumter",),
    2015: (
        "Baker",
        "Colquitt",
        "Dougherty",
        "Lee",
        "Randolph",
        "Schley",
        "Sumter",
        "Terrell",
    ),
    2016: (
        "Baker",
        "Calhoun",
        "Dougherty",
        "Lee",
        "Mitchell",
        "Randolph",
        "Schley",
        "Sumter",
        "Terrell",
        "Worth",
    ),
    2017: ("Bacon",),
    2020: ("Upson",),
    2021: ("Upson",),
    2022: ("Baldwin", "Bibb", "Crawford", "Taylor", "Upson"),
}
# The example the prose quotes: Dougherty's stays (all, medicare, other).
DOUGHERTY = "13095"
DOUGHERTY_STAYS = {
    2015: (11_432, 2_848, 3_757),
    2016: (10_390, 316, 8_499),
    2017: (10_444, 4_398, 301),
}

PINS = [
    *(
        pay.state_pin(2024, p, **{COUNT: n, TOTAL: STATE_2024["all"]})
        for p, n in STATE_2024.items()
        if p != "all"
    ),
    *(pay.state_pin(y, "peachcare", **{COUNT: n}) for y, n in PEACHCARE_STAYS.items()),
    *(pay.state_pin(y, p, **{COUNT: n}) for (p, y), n in SHIFTS.items()),
    *(
        {
            "county_fips": DOUGHERTY,
            "year": y,
            "payer": p,
            "cause": "all",
            COUNT: n,
            TOTAL: stays[0],
        }
        for y, stays in DOUGHERTY_STAYS.items()
        for p, n in zip(("medicare", "other"), stays[1:], strict=True)
    ),
]

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def build_gold(manifest: TransformManifest, years: tuple[int, ...]) -> pl.DataFrame:
    """The page's payer list and cause tree checked, then every year read,
    checked and finished one at a time (``_payer.build_gold``)."""
    manifest.add_note("page_payer_labels", pay.check_page_payers(PAYER_TOPIC))
    manifest.add_note(
        "cause_hierarchy_oasis_labels", rt.check_page_cause_tree(PAYER_TOPIC)
    )
    manifest.add_note("cause_groups", {g: list(c) for g, c in CAUSES.groups.items()})
    if (NUM_GROUPS, NUM_CHILDREN) != (15, 68):
        raise ValueError(f"{NUM_GROUPS} groups / {NUM_CHILDREN} causes, not 15 / 68")
    return pay.build_gold(PAYER_TOPIC, years, manifest)


def _state_all_causes(gold: pl.DataFrame) -> pl.DataFrame:
    return gold.filter(pl.col("county_fips").is_null() & (pl.col("cause") == "all"))


def coding_blocks(gold: pl.DataFrame, names: dict[str, str]) -> dict:
    """The county-years where one payer takes a block of the stays (the
    screen above), checked against ``CODING_BLOCKS``, and the share of the
    statewide swings in all other payers that the 2016 and 2022 clusters
    make (Georgia's change in its 'other' stays, all causes). The screen is
    ``_payer``'s, shared by every payer topic."""
    flagged = pay.flag_coding_blocks(
        pay.screen_rows(gold, PAYER_TOPIC),
        PAYER_TOPIC,
        points=SCREEN_POINTS,
        min_events=SCREEN_MIN_STAYS,
    )
    pay.check_coding_blocks(pay.blocks_by_year(flagged, names), CODING_BLOCKS)
    by_name = {v: k for k, v in names.items()}

    def other(year: int, counties: tuple[str, ...] | None) -> int:
        cond = (pl.col("year") == year) & (pl.col("cause") == "all")
        cond = cond & (pl.col("payer") == "other")
        if counties is None:
            cond = cond & pl.col("county_fips").is_null()
        else:
            cond = cond & pl.col("county_fips").is_in([by_name[c] for c in counties])
        return int(gold.filter(cond)[COUNT].sum())

    def part(cluster: int, y0: int, y1: int) -> float:
        counties = CODING_BLOCKS[cluster]
        return (other(y1, counties) - other(y0, counties)) / (
            other(y1, None) - other(y0, None)
        )

    return {
        "county_payer_years": flagged.height,
        "county_years": sum(len(c) for c in CODING_BLOCKS.values()),
        "cluster_2016_part_of_2015_2016_rise": round(part(2016, 2015, 2016), 2),
        "cluster_2016_part_of_2016_2017_fall": round(part(2016, 2016, 2017), 2),
        "cluster_2022_part_of_2022_2023_fall": round(part(2022, 2022, 2023), 2),
    }


def facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest."""
    pay.assert_pins(gold, PINS, KEY_METRIC)
    firsts = pay.first_years_with_events(gold, PAYER_TOPIC)
    late = {p: y for p, y in firsts.items() if y > EXPECTED_YEARS[0]}
    if late != {"peachcare": PEACHCARE_FROM}:
        raise ValueError(f"payers first recorded after 2000 moved: {late}")
    state = _state_all_causes(gold)
    peach_after = state.filter(
        (pl.col("payer") == "peachcare") & (pl.col("year") > 2007)
    )[COUNT]
    unknown = (
        state.filter(pl.col("payer") == "unknown")
        .select("year", KEY_METRIC)
        .sort("year")
    )
    unknown_late_max = float(
        unknown.filter(pl.col("year") >= UNKNOWN_SMALL_FROM)[KEY_METRIC].max()
    )
    unknown_early = unknown.filter(pl.col("year") < UNKNOWN_SMALL_FROM)[KEY_METRIC]
    if unknown_late_max >= UNKNOWN_SMALL_MAX or float(unknown_early.min()) < 0.004:
        raise ValueError(f"unknown payer's share moved: {unknown}")
    # The largest unknown share of a county's stays (all causes): where payer
    # recording failed most.
    dim = load_counties_dimension()
    names = dict(zip(dim["county_fips"], dim["county_name"], strict=True))
    counties = gold.filter(
        pl.col("county_fips").is_not_null() & (pl.col("cause") == "all")
    )
    top_unknown = (
        counties.filter(pl.col("payer") == "unknown")
        .sort(
            [KEY_METRIC, "year", "county_fips"],
            descending=[True, False, False],
            nulls_last=True,
        )
        .row(0, named=True)
    )
    top_unknown_late = (
        counties.filter(
            (pl.col("payer") == "unknown") & (pl.col("year") >= UNKNOWN_SMALL_FROM)
        )
        .sort(
            [KEY_METRIC, "year", "county_fips"],
            descending=[True, False, False],
            nulls_last=True,
        )
        .row(0, named=True)
    )
    # County ranges of the self-pay and Medicaid shares in 2024 (all causes),
    # with the counties at each end (description).
    ranges = {}
    for payer in ("medicaid", "self_pay"):
        sub = counties.filter(
            (pl.col("payer") == payer) & (pl.col("year") == 2024)
        ).sort(KEY_METRIC, "county_fips")
        lo, hi = sub.row(0, named=True), sub.row(-1, named=True)
        ranges[payer] = {
            "min": round(lo[KEY_METRIC], 4),
            "min_county": names[lo["county_fips"]],
            "max": round(hi[KEY_METRIC], 4),
            "max_county": names[hi["county_fips"]],
        }
    zero = pay.zero_denominator_rows(gold, PAYER_TOPIC)
    if zero["rows"] != zero["share_nulls"]:
        raise ValueError(f"NULL shares are not exactly the zero denominators: {zero}")
    shares_2024 = {
        p: round(s, 4) for p, s in pay.state_shares(gold, PAYER_TOPIC, 2024).items()
    }
    out = {
        "state_shares_2024": shares_2024,
        "first_year_with_stays": firsts,
        "peachcare_after_2007_min": int(peach_after.min()),
        "peachcare_after_2007_max": int(peach_after.max()),
        "unknown_share_by_year": {str(y): round(s, 5) for y, s in unknown.iter_rows()},
        "unknown_share_before_2012_min": round(float(unknown_early.min()), 4),
        "unknown_share_before_2012_max": round(float(unknown_early.max()), 4),
        "unknown_share_from_2012_max": round(unknown_late_max, 4),
        "top_county_unknown": {
            "county": names[top_unknown["county_fips"]],
            **{
                k: top_unknown[k]
                for k in ("year", "county_fips", KEY_METRIC, COUNT, TOTAL)
            },
        },
        "top_county_unknown_from_2012": {
            "county": names[top_unknown_late["county_fips"]],
            **{
                k: top_unknown_late[k]
                for k in ("year", "county_fips", KEY_METRIC, COUNT, TOTAL)
            },
        },
        "county_share_ranges_2024": ranges,
        "medicaid_share_2023": round(
            SHIFTS[("medicaid", 2023)]
            / state.filter((pl.col("payer") == "medicaid") & (pl.col("year") == 2023))[
                TOTAL
            ].item(),
            4,
        ),
        "zero_denominator": zero,
        "coding_blocks": coding_blocks(gold, names),
    }
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Hospital Discharges by Payer (OASIS Detailed Causes, Nested)"
SUMMARY = (
    "Each payer's share of inpatient hospital stays (Medicaid, Medicare, private, "
    "self-pay, PeachCare, other, unknown) by principal diagnosis, Georgia and its "
    f"counties, {YEARS_TEXT} (DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/discharge"
SCOPE = "inpatient stays of Georgia residents in Georgia's non-federal hospitals"


def _pct(x: float) -> str:
    return f"{x:.1%}"


def description_text(f: dict) -> str:
    s, r = f["state_shares_2024"], f["county_share_ranges_2024"]
    return (
        "Payer mix of inpatient hospital stays (discharges) of Georgia residents: "
        "each payer's share of the stays, by the primary payer the hospital "
        "recorded (Medicaid, Medicare, private insurance, self-pay, PeachCare, all "
        "other payers, unknown) and by principal diagnosis in Georgia DPH OASIS's "
        f"Detailed cause list, nested ({NUM_GROUPS} cause groups and the "
        f"{NUM_CHILDREN} causes listed within them, plus all causes). Georgia and "
        f"each of its 159 counties, {YEARS_TEXT}: the payer's share of the stays "
        "(key metric, our calculation), the payer's stays and all stays of the "
        "place, year and cause. Georgia 2024, all causes: Medicare "
        f"{_pct(s['medicare'])}, private insurance {_pct(s['private_insurance'])}, "
        f"Medicaid {_pct(s['medicaid'])}, self-pay {_pct(s['self_pay'])}; by county "
        f"Medicaid runs from {_pct(r['medicaid']['min'])} "
        f"({r['medicaid']['min_county']}) to {_pct(r['medicaid']['max'])} "
        f"({r['medicaid']['max_county']}) and self-pay "
        f"from {_pct(r['self_pay']['min'])} ({r['self_pay']['min_county']}) to "
        f"{_pct(r['self_pay']['max'])} ({r['self_pay']['max_county']}). Use it "
        "for who pays for hospital stays, overall or for one condition. For "
        f"discharge rates, comparisons across places, race and sex use "
        f"{RATE_TOPIC_NAME}, whose stays are this topic's {TOTAL}: never add "
        "across the two."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    unknown_top = f["top_county_unknown"]
    unknown_late = f["top_county_unknown_from_2012"]
    sh = SHIFTS
    return (
        f"{pay.limitations_lead(EVENT, SCOPE, RATE_TOPIC_NAME)} Causes nest: never "
        "add them. Some county-years reflect a hospital's payer coding. peachcare "
        "(PeachCare for Kids, which began covering children "
        f"in 1998) has no stay in any place before {PEACHCARE_FROM}, so it has no "
        f"rows then (not recorded, so no value can exist), then "
        f"{PEACHCARE_STAYS[2006]:,} in Georgia in 2006, "
        f"{PEACHCARE_STAYS[2007]:,} in 2007 and {f['peachcare_after_2007_min']}-"
        f"{f['peachcare_after_2007_max']} a year after: hospitals rarely record it "
        "as the primary payer, and its stays are probably counted under other "
        "payers (our reading). Coding shifts between payers: in 2006 "
        f"Georgia's Medicaid stays fall ({sh[('medicaid', 2005)]:,} in 2005, "
        f"{sh[('medicaid', 2006)]:,} in 2006, {sh[('medicaid', 2007)]:,} in 2007) "
        "while private insurance rises ("
        f"{sh[('private_insurance', 2005)]:,}, {sh[('private_insurance', 2006)]:,}, "
        f"{sh[('private_insurance', 2007)]:,}), the year Georgia moved most Medicaid "
        "and PeachCare members into managed-care plans (Georgia Families; the link "
        "is our reading); all other payers jump in 2007 "
        f"({sh[('other', 2006)]:,} in 2006, {sh[('other', 2007)]:,}) as unknown "
        f"falls ({sh[('unknown', 2006)]:,}, {sh[('unknown', 2007)]:,}), and move "
        f"again in 2016 ({sh[('other', 2015)]:,} in 2015, {sh[('other', 2016)]:,}, "
        f"then {sh[('other', 2017)]:,} in 2017) and 2023 ({sh[('other', 2022)]:,} in "
        f"2022, {sh[('other', 2023)]:,}, as private insurance rises from "
        f"{sh[('private_insurance', 2022)]:,} to {sh[('private_insurance', 2023)]:,})"
        f". Medicaid's share falls from {_pct(f['medicaid_share_2023'])} in 2023 to "
        f"{_pct(f['state_shares_2024']['medicaid'])} in 2024 "
        f"({sh[('medicaid', 2023)]:,} to {STATE_2024['medicaid']:,} stays), after "
        "Medicaid's pandemic continuous enrollment ended in 2023 (our reading). "
        f"{coding_blocks_sentence(f['coding_blocks'])} Unknown "
        f"payer is {_pct(f['unknown_share_before_2012_min'])}-"
        f"{_pct(f['unknown_share_before_2012_max'])} of Georgia's stays a year "
        f"before {UNKNOWN_SMALL_FROM} and at most "
        f"{f['unknown_share_from_2012_max']:.2%} from {UNKNOWN_SMALL_FROM}, but up "
        f"to {_pct(unknown_top[KEY_METRIC])} of a county's ({unknown_top['county']} "
        f"{unknown_top['year']}; from {UNKNOWN_SMALL_FROM} at most "
        f"{_pct(unknown_late[KEY_METRIC])}, {unknown_late['county']} "
        f"{unknown_late['year']}), which lowers every "
        f"other payer's share there. {pay.CODING_CAUTION} {hosp.COVERAGE_SENTENCE} "
        f"{hosp.ICD10CM_SENTENCE}, 2015 mixing both; {NO_ICD10CM_CAUSE} has no "
        f"rows from {hosp.NO_ICD10CM_FROM} (P20-P21, codes ICD-10-CM does not "
        "have, so no stay can carry it). There is no payer total row: "
        f"{TOTAL} is every stay of the place, year and cause. A share is NULL "
        "only where the place had no stays for the cause in the year. "
        f"{hosp.REPORTING_GAPS_SENTENCE} {EXPECTED_YEARS[-1]}, the newest year, was "
        f"added to OASIS on {NEWEST_YEAR_ADDED}; OASIS marks no year provisional. "
        f"Counties add up to Georgia. {pay.RATES_NOT_SERVED_SENTENCE} Also not "
        "served: OASIS's deduplicated measures (people rather than stays), "
        "significance flags and percents. tract_geoid is always NULL."
    )


def coding_blocks_sentence(b: dict) -> str:
    """Fix 1: the county-years where one payer takes a block of the stays."""
    d = DOUGHERTY_STAYS
    listed = "; ".join(
        f"{year} {', '.join(names)}" for year, names in CODING_BLOCKS.items()
    )
    others_2016 = [c for c in CODING_BLOCKS[2016] if c != "Dougherty"]
    return (
        f"In {b['county_years']} county-years one payer takes a block of a county's "
        "stays and then drops back, which probably reflects one hospital's payer "
        "coding, not the county's payer mix (our reading; a payer's share more "
        f"than {SCREEN_POINTS * 100:.0f} points from the county's own median over "
        f"the years, with {SCREEN_MIN_STAYS} or more stays). Dougherty 2016: "
        f"Medicare {_pct(d[2016][1] / d[2016][0])} and all other payers "
        f"{_pct(d[2016][2] / d[2016][0])} of {d[2016][0]:,} stays, against Medicare "
        f"{_pct(d[2015][1] / d[2015][0])} in 2015 and {_pct(d[2017][1] / d[2017][0])} "
        f"in 2017. {', '.join(others_2016[:-1])} and {others_2016[-1]} look the same "
        "in 2016; with Dougherty they make "
        f"{b['cluster_2016_part_of_2015_2016_rise']:.0%} of Georgia's 2015-2016 "
        f"rise in all other payers and {b['cluster_2016_part_of_2016_2017_fall']:.0%}"
        " of its 2017 fall, and the 2022 counties "
        f"{b['cluster_2022_part_of_2022_2023_fall']:.0%} of its 2023 fall. All of "
        f"them: {listed}. Compare a county's shares across years with care."
    )


def usage_text() -> str:
    return (
        f"Look up payer mix with {KEY_METRIC}: the payers (seven from "
        f"{PEACHCARE_FROM}, six before) for one place, year and cause (pin "
        "cause = 'all' for every stay), or one payer over time. "
        f"There is no payer total row: {TOTAL} is every stay. Combine places or "
        f"years within one payer and cause by adding counts: SUM({COUNT}) / "
        f"SUM({TOTAL}), never an average of shares. {COUNT} adds up across the "
        f"payers to {TOTAL}, which repeats on every payer row, so never sum it "
        "across payers. Causes nest, so never sum across causes; compare causes "
        f"only within one level. These are stays, not people. {RATE_TOPIC_NAME} "
        f"counts the same stays (its {COUNT} equals this topic's {TOTAL}) and has "
        "the rates, race and sex: never add figures across the two. peachcare "
        f"has rows from {PEACHCARE_FROM}. Read directly with DuckDB over Parquet."
    )


def column_specs(f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    s = f["state_shares_2024"]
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
            "example": "13067",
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
            "name": "cause",
            "type": "string",
            "nullable": False,
            "example": "all",
            # 84 values: above the emitter's 20-value inference, so authored
            # (it declares the `all` total consumers pin).
            "validValues": CAUSES.valid_values,
            "short_description": "Principal diagnosis (OASIS detailed cause, nested)",
            "description": hosp.cause_description(CAUSES, "discharge"),
        },
        pay.payer_column(
            "the hospital recorded for the stay", hosp.HOSPITAL_DEFINITIONS_URL
        ),
        pay.share_column(
            MEASURE,
            EVENT,
            "Share of Discharges",
            pay.share_null_meaning(f["zero_denominator"], EVENT),
            (
                f"Georgia 2024, all causes: medicare {s['medicare']}, "
                f"private_insurance {s['private_insurance']}, medicaid "
                f"{s['medicaid']}, self_pay {s['self_pay']}, other {s['other']}, "
                f"unknown {s['unknown']}, peachcare {s['peachcare']}."
            ),
        ),
        pay.count_column(
            MEASURE,
            EVENT,
            "Inpatient stays (discharges): a person admitted twice counts twice.",
        ),
        pay.total_column(MEASURE, EVENT),
    ]


# =============================================================================
# 6. Quality checks (§15b)
# =============================================================================


def quality_checks() -> list[dict]:
    return [
        *pay.share_quality_checks(PAYER_TOPIC, EVENT),
        *pay.cause_hierarchy_checks(CAUSES, COUNT, EVENT),
        hosp.full_grid_check(
            ROWS_BY_YEAR,
            (
                f"Every year has {NUM_PLACES} places x {NUM_CAUSES} causes x 7 "
                f"payers, less peachcare before {PEACHCARE_FROM} and "
                f"{NO_ICD10CM_CAUSE} from {hosp.NO_ICD10CM_FROM}."
            ),
        ),
        {
            "name": "covid_19_zero_before_2020",
            "description": "covid_19 has no stays before 2020.",
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE cause = 'covid_19' AND "
                f"year < 2020 AND {TOTAL} <> 0"
            ),
            "mustBe": 0,
        },
    ]


# Authored (the derived ones pin nothing).
EXAMPLE_QUERIES = [
    {
        "description": "Payer mix of Georgia's stays, latest year, all causes",
        "query": (
            f"SELECT payer, {KEY_METRIC}, {COUNT}, {TOTAL} FROM {TOPIC} WHERE "
            f"year = {EXPECTED_YEARS[-1]} AND county_fips IS NULL AND cause = 'all' "
            f"ORDER BY {KEY_METRIC} DESC"
        ),
    },
    {
        "description": "Medicaid's share of each county's stays, latest year",
        "query": (
            f"SELECT county_fips, {KEY_METRIC}, {COUNT}, {TOTAL} FROM {TOPIC} WHERE "
            f"year = {EXPECTED_YEARS[-1]} AND county_fips IS NOT NULL AND cause = "
            f"'all' AND payer = 'medicaid' ORDER BY {KEY_METRIC} DESC"
        ),
    },
    {
        "description": "Who pays for asthma stays in Georgia, over time",
        "query": (
            f"SELECT year, payer, {KEY_METRIC} FROM {TOPIC} WHERE county_fips IS "
            "NULL AND cause = 'asthma' ORDER BY year, payer"
        ),
    },
]


def emit_contract(f: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(f),
        title=TITLE,
        summary=SUMMARY,
        columns=column_specs(f),
        source=(
            f"{rt.SOURCE}, Hospital Discharges by payor (OASIS Detailed Causes; "
            "Georgia Hospital Association billing data)"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations_text(f),
        usage=usage_text(),
        quality_checks=quality_checks(),
        example_queries=EXAMPLE_QUERIES,
        # Nothing is suppressed: OASIS publishes every payer count, and the
        # share is NULL only on a zero denominator (its null_meaning).
        suppressed_to_null=False,
        zero_is_real=True,
        non_additive=[
            {
                "column": "cause",
                "reason": (
                    f"Causes nest: each of the {NUM_GROUPS} groups contains the "
                    "causes listed in it and all contains every stay, so stays "
                    "summed across causes count the same stays more than once."
                ),
            },
            pay.payer_non_additive(MEASURE, EVENT),
        ],
        partitions=[pay.payer_partition(PAYER_TOPIC, EVENT)],
        search_aliases={
            "en": [
                "who pays hospital stays",
                "hospital payer mix",
                "medicaid hospital stays",
                "medicare hospital stays",
                "uninsured hospital patients",
                "self-pay hospital stays",
                "hospital insurance type",
                "private insurance hospital",
                "peachcare hospital stays",
                "medical bills hospital",
            ],
            "es": [
                "quién paga hospitales",
                "pagador hospitalario",
                "hospitalizaciones con medicaid",
                "hospitalizaciones con medicare",
                "pacientes sin seguro",
                "seguro médico hospital",
                "asegurados y sin seguro",
                "seguro privado",
                "pago particular",
                "peachcare",
            ],
        },
    )


# =============================================================================
# 7. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # check_bronze_years reads only bronze_dir and first_year (a PayerTopic).
    years = rt.check_bronze_years(PAYER_TOPIC, EXPECTED_YEARS)
    combined = build_gold(manifest, years)
    # No §4b mask: counts are whole and published, and the share is a
    # proportion of its own denominator by construction (checked).
    f = facts(combined, manifest)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(
        combined, required_non_null=["year", "cause", "payer", COUNT, TOTAL]
    )

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    pay.export_by_year(combined, GOLD_DIR, PAYER_TOPIC, years)
    manifest.write(GOLD_DIR)

    emit_contract(f)

    # Free the gold frame before the validator's DuckDB pass (shared machine).
    rows = combined.height
    del combined
    gc.collect()
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {rows:,} rows")


if __name__ == "__main__":
    main()

"""Transform OASIS emergency room visits by payer into er_visits_by_payer.

Each payer's share of the emergency room visits of Georgia residents that did
not end in an inpatient admission, by the primary payer the hospital recorded
(Medicaid, Medicare, private insurance, self-pay, PeachCare, all other payers,
unknown) and by principal diagnosis in OASIS's Detailed cause list (nested:
15 groups and the 68 causes listed under them, plus all causes), for Georgia
and its 159 counties, 2002-2025: the payer's share of the visits (key metric,
our calculation), the payer's visits and all visits of the place, year and
cause.

Bronze: the shared directory ``data/bronze/health/oasis/dtt_er`` (the ER
module's GetData responses: the ``detailed`` cause batches of the ``payer``
requests, and of the ``none`` requests for a cross-check), this topic's
``bronze:`` field. The OASIS payer helper ``src/etl/health/oasis/_payer.py``
does the reading (through ``_rate_topic``'s public decoder), the payer and
cause mapping, every summary-row and partition cross-check, the share and the
gold finish, the county coding-block screen and the rows dropped;
``_hospital.py`` supplies the hospital Detailed cause tree, the ER cause
glosses and ``cause`` description (shared with ``er_visits_by_cause``, so the
two topics describe their shared codes the same way) and shared hospital
prose. This file supplies the pins, facts, ER prose, the screen's thresholds
and pinned set, and the ER quality checks.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
family 1, "emergency room visit", whose payer rows go in this
``..._by_payer`` topic, decided by Shane 2026-10-27): the payer's share, the
payer's visits and all visits measure the same event, the ER visit; the two
counts are the share's numerator and denominator. OASIS's payer "rates" are
not served (each divides by the whole place's population: invalid), nor are
the deduplicated measures (people, family 2), significance flags and
percents.

Key metric (§4c; decided by Shane 2026-10-27, binding): ``pct_of_er_visits``
(``proportion``) = ``num_er_visits`` / ``num_er_visits_all_payers``, the
payer's visits over all visits of the same place, year and cause, with both
counts as its ``metric_component`` numerator and denominator. The denominator
includes unknown payer, so the payers' shares add to 1; a zero denominator
gives NULL. There is no ``all`` payer row (decision 13).

Decisions (the run report lists each as made here):

1. **Years 2002-2025**, everything bronze holds (OASIS's ER module starts in
   2002; ``PayerTopic.first_year`` 2002), pinned as ``EXPECTED_YEARS``; 2025
   was added on 2026-09-03.
2. **An ER visit** is one visit to the emergency room of a Georgia
   non-federal hospital by a Georgia resident, by county of residence, that
   did **not** end in an inpatient admission (OASIS's DefMorb.html: the two
   are "mutually exclusive"). Admitted ER patients are discharges, whose
   payers are ``hospital_discharges_by_payer``; said inside Data Talk's cut.
3. **Grain:** place x year x cause x payer. ``cause`` is the hospital
   Detailed list with ``er_visits_by_cause``'s codes, ``non_additive`` (it
   nests); ``payer`` has no total (decision 13) and is additive for
   ``num_er_visits`` (the payers add up to ``num_er_visits_all_payers``,
   checked exactly on every row of every response) but not for
   ``num_er_visits_all_payers``, which repeats on every payer row
   (``non_additive`` scoped to it). No ``demographic`` column: payer is never
   crossed with race or sex (one request per breakdown).
4. **The payer list is pinned** (``_payer.PAYER_CODES``): the page's
   ``payor.json``, every request and every response carry the same eight
   labels in every year 2002-2025; any other label stops the run.
5. **OASIS never suppresses a payer count** (``_payer.check_counts`` stops
   otherwise; 0 coded or NULL counts in the 3,060,288 decoded rows), so the
   share undoes no suppression and the counts are never NULL.
6. **The denominator is the cause topic's counts:** OASIS's ``All Payors``
   row equals the ``none`` response (er_visits_by_cause's source) for every
   place, year and cause, checked on every run (322,560 rows). Never add
   across the two topics (description, usage, limitations).
7. **PeachCare before it was recorded has no rows** (Shane, 2026-10-29,
   decision 5a, as in discharges): ``peachcare`` is 0 in every place
   2002-2005, then 24,113 visits in 2006, 1,314 in 2007 and 660-8,564 a year
   after; its rows of 2002-2005 are dropped (``_payer.peachcare_rules``),
   proved to be 0 and recorded as filtered. ``lack_of_oxygen_to_the_fetus``
   (P20-P21, not in ICD-10-CM) has no rows from 2016 (decision 1).
8. **Statewide payer shifts pinned and caveated** (kept as published): the
   low 2002 Medicaid share (Fulton's visits low that year), 2006 (Medicaid
   down, private up, PeachCare appears), the 2007 self-pay block, 2008-2010
   (private down, Medicaid up), the 2020 pandemic drop, self-pay's 2020-2023
   fall, Medicaid's 2024-2025 fall and private insurance's 2023-2025 rise.
9. **County payer-coding blocks** (the discharge topic's data-review-claude
   Fix 1, reused): with the same screen (a payer's share more than 25 points
   from the county's own median over the years, with at least 300 visits),
   154 county-years in 63 counties, most for one to a few years before
   dropping back (Cobb 2007: self-pay 81.7%; Dougherty 2016: all other
   payers 81.2%). Kept as published (no mask); the set is pinned
   (``CODING_BLOCKS``, ``coding_blocks``), listed in ``limitations`` and
   named by a short clause inside Data Talk's cut. The description's county
   ranges leave out the year's coding-block counties (Fannin 2024: unknown
   50.5%, so Medicaid 8.5%).
10. **No rate columns** (OASIS's payer rates are invalid) and no population.
11. **NULL share only where the place had no visits for the cause** (all
    payer rows of the place, year and cause): a share of nothing is undefined.
12. **Pinned figures**: every number the prose quotes is pinned (``PINS``)
    or computed from gold and checked (``facts``), including the two ER
    visit counts the shared ER cause glosses quote.
13. **No ``all`` payer row** (Shane, 2026-10-29, decision 5b): its share was
    always 1 and its count is ``num_er_visits_all_payers``, already on every
    payer row (``_payer.read_year`` drops it, recorded as filtered). The
    pins on all visits read that column.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read; each response goes through the shared decoder (``_dtt.decode``
via ``_rate_topic.decode_file``), which raises unless the value count is
exactly rows x measures. Rows per response are on the manifest
(``files_processed``); every decoded row not carried to gold (OASIS's summary
rows) is recorded as filtered with its reason.

Memory: one response is decoded at a time and each year is finished before
the next is read (``_payer.build_gold``); gold is exported a year at a time.
Measured 2026-10-29: the build peaks near 0.8 GB.

Dedup tie-break: a documented no-op. Each (year, place, cause, payer) is built
once from one response row; ``sort_col`` = ``num_er_visits`` would keep the
published count if a key ever repeated, and the collision guard runs first.

§4b masks: none. Counts are whole and >= 0 and the share is in [0, 1] by
construction (count <= all-payer count, checked).

Quality checks authored (§15b): the share formula; NULL share exactly on a
zero denominator; no total row; the denominator the same on every payer
row; the payers add to it (counts, every payer of the year present) and to
1 (shares); count <= all-payer count; counties add to Georgia; the cause
hierarchy per payer; the full grid of each year; no peachcare row before
2006 and no lack_of_oxygen_to_the_fetus row from 2016; covid_19 0 before
2020; sids 0 from 2016; tract_geoid NULL; year >= 2002.

Usage:
    uv run python -m src.etl.health.oasis.er_visits_by_payer.transform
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

TOPIC = "er_visits_by_payer"
RATE_TOPIC_NAME = "er_visits_by_cause"
DISCHARGE_PAYER_TOPIC = "hospital_discharges_by_payer"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_er"
GOLD_DIR = Path("data/gold/health/er_visits_by_payer")

# OASIS's ER module starts in 2002 (decision 1); a new year stops the run
# until the dated prose (2025 is the newest year) is updated.
FIRST_YEAR = 2002
EXPECTED_YEARS = tuple(range(FIRST_YEAR, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST_YEAR = EXPECTED_YEARS[-1]
NEWEST_YEAR_ADDED = "2026-09-03"  # catalog B3 (OASIS update log)

MEASURE = pay.PayerMeasure(
    count=hosp.ER_MEASURES.count,  # "Emergency Room Visits"
    count_col=hosp.ER_MEASURES.count_col,  # "num_er_visits"
    share_col="pct_of_er_visits",
)
KEY_METRIC = MEASURE.share_col
COUNT = MEASURE.count_col
TOTAL = MEASURE.total_col  # "num_er_visits_all_payers"
EVENT = "visits"  # the plural noun the shared prose uses

# The hospital Detailed list with the cause topic's codes (decision 3).
CAUSES = hosp.hospital_detailed_causes()
NUM_GROUPS = len(CAUSES.groups)  # 15
NUM_CHILDREN = len(CAUSES.listed_codes)  # 68
NUM_CAUSES = len(CAUSES.codes)  # 84, all included
PAYER_TOPIC = pay.PayerTopic(
    module="er",
    bronze_dir=BRONZE_DIR,
    measure=MEASURE,
    causes=CAUSES,
    first_year=FIRST_YEAR,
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
# 3. Pinned figures (Georgia, all causes, unless a FIPS is given). A re-pull
#    that moves one stops the run.
# =============================================================================

# Georgia's visits by payer in 2024, the year the description quotes.
STATE_2024 = {
    "all": 4_030_949,
    "medicaid": 921_884,
    "medicare": 795_668,
    "private_insurance": 1_341_458,
    "self_pay": 747_485,
    "peachcare": 951,
    "other": 203_936,
    "unknown": 19_567,
}
# PeachCare (decision 7): no rows before 2006, then these visits.
PEACHCARE_FROM = pay.PEACHCARE_RECORDED_FROM
PEACHCARE_VISITS = {2006: 24_113, 2007: 1_314}
# Georgia's visits by payer the prose quotes (decision 8).
SHIFTS = {
    ("medicaid", 2002): 649_047,
    ("medicaid", 2003): 807_802,
    ("self_pay", 2006): 835_851,
    ("self_pay", 2007): 1_084_651,
    ("self_pay", 2008): 865_273,
    ("medicaid", 2019): 1_135_480,
    ("medicaid", 2020): 790_953,
    ("all", 2019): 4_159_155,
    ("all", 2020): 3_246_307,
    ("medicaid", 2023): 1_088_806,
    ("medicaid", 2025): 884_106,
    ("private_insurance", 2022): 942_158,
    ("private_insurance", 2025): 1_406_529,
}
# The low first year (decision 8): Fulton's visits, 2002 and 2003.
FULTON = "13121"
FULTON_VISITS = {2002: 189_115, 2003: 250_897}

# Unknown payer is small in these years only (facts check the bound).
UNKNOWN_LOW_YEARS = (2012, 2018)
UNKNOWN_LOW_MAX = 0.002

# sids has no visits from 2016, an undocumented break (R95 is in ICD-10-CM,
# so its 0s are kept); lack_of_oxygen_to_the_fetus (P20-P21, codes ICD-10-CM
# does not have) has no rows from 2016 (decision 1, as in the cause topic).
ZERO_FROM_2016 = {"sids": "an undocumented break"}
NO_ICD10CM_CAUSE = hosp.NO_ICD10CM_CAUSE
# The two ER visit counts the shared ER cause glosses quote
# (_hospital.ER_CAUSE_GLOSS, other CLRD in 2014 and 2017), pinned here too.
CLRD = "other_chronic_lower_respiratory_diseases"
CLRD_VISITS = hosp.ER_CLRD_VISITS

# County-years where a payer's share sits far from the county's usual level,
# mostly for one to a few years, probably one hospital's payer coding
# (decision 9; kept as published, no mask). Screen, on cause = 'all': a
# payer's share more than SCREEN_POINTS from that county's own median share
# over the years, with at least SCREEN_MIN_VISITS visits (the discharge
# topic's screen). The set is pinned (facts): a re-pull that changes it stops
# the run until the set and the prose are updated.
SCREEN_POINTS = 0.25
SCREEN_MIN_VISITS = 300
CODING_BLOCKS: dict[int, tuple[str, ...]] = {
    2002: (
        "Bibb",
        "Carroll",
        "Crisp",
        "Fayette",
        "Gilmer",
        "Henry",
        "Peach",
        "Pickens",
        "Schley",
        "Spalding",
        "Sumter",
    ),
    2003: (
        "Carroll",
        "Gilmer",
        "Haralson",
        "Henry",
        "Lumpkin",
        "Pickens",
        "Sumter",
        "Wilkes",
    ),
    2004: ("Gilmer", "Lumpkin", "Pickens", "Sumter"),
    2005: ("Gilmer", "Henry", "Lumpkin"),
    2006: ("Henry",),
    2007: (
        "Atkinson",
        "Cherokee",
        "Cobb",
        "Coffee",
        "Dawson",
        "Douglas",
        "Fayette",
        "Forsyth",
        "Glascock",
        "Gordon",
        "Grady",
        "Henry",
        "Irwin",
        "McDuffie",
        "Paulding",
        "Pickens",
        "Schley",
        "Sumter",
        "Thomas",
        "Tift",
        "Turner",
        "Warren",
    ),
    2008: (
        "Atkinson",
        "Chatham",
        "Coffee",
        "Glynn",
        "Henry",
        "McDuffie",
        "McIntosh",
        "Stewart",
        "Warren",
        "Webster",
    ),
    2009: (
        "Camden",
        "Glynn",
        "Henry",
        "McDuffie",
        "McIntosh",
        "Stewart",
        "Sumter",
        "Warren",
        "Webster",
    ),
    2010: ("Camden", "Glynn", "McIntosh", "Schley", "Sumter"),
    2011: (
        "Camden",
        "Early",
        "Glynn",
        "McIntosh",
        "Murray",
        "Schley",
        "Sumter",
        "Whitfield",
    ),
    2012: ("Clay", "Early", "Houston", "Morgan", "Schley", "Sumter"),
    2013: (
        "Clay",
        "Early",
        "Morgan",
        "Murray",
        "Randolph",
        "Schley",
        "Sumter",
        "Webster",
        "Whitfield",
        "Worth",
    ),
    2014: ("Bacon", "Miller", "Morgan", "Randolph", "Schley", "Sumter"),
    2015: ("Clay", "Morgan", "Randolph", "Schley", "Sumter", "Webster", "Worth"),
    2016: (
        "Calhoun",
        "Clay",
        "Dougherty",
        "Lee",
        "Macon",
        "Morgan",
        "Randolph",
        "Schley",
        "Sumter",
        "Terrell",
        "Webster",
        "Worth",
    ),
    2017: ("Clay", "Morgan", "Randolph", "Upson"),
    2018: ("Randolph", "Upson"),
    2019: ("Randolph", "Upson"),
    2020: ("Randolph", "Upson"),
    2021: ("Dade", "Taylor", "Upson", "Walker"),
    2022: (
        "Baldwin",
        "Crawford",
        "Dade",
        "Peach",
        "Taylor",
        "Upson",
        "Walker",
        "Wilkinson",
    ),
    2023: ("Dade", "Fannin", "Walker"),
    2024: ("Dade", "Fannin"),
    2025: ("Dade", "Fannin", "Franklin", "Greene", "Hart"),
}
# Counties whose screened run lasts years, named in the prose (their longest
# run, read from CODING_BLOCKS).
LONG_RUNS = ("Sumter", "Randolph", "Upson")
# The examples the prose quotes: (all visits, the payer's visits) by year.
COBB = "13067"
COBB_SELF_PAY = {
    2006: (160_496, 39_039),
    2007: (156_158, 127_621),
    2008: (164_179, 43_664),
}
DOUGHERTY = "13095"
DOUGHERTY_OTHER = {
    2015: (54_368, 12_500),
    2016: (32_798, 26_617),
    2017: (27_182, 1_640),
}
# The statewide swings the clusters explain: (cluster year, payer, from, to).
CLUSTER_SWINGS = (
    (2007, "self_pay", 2006, 2007),
    (2007, "self_pay", 2007, 2008),
    (2016, "other", 2015, 2016),
    (2016, "other", 2016, 2017),
    (2022, "other", 2022, 2023),
)


def _county_pins(fips: str, payer: str, series: dict[int, tuple[int, int]]) -> list:
    """Pins on a county's all-cause visits: one payer's and all visits (the
    denominator on its row)."""
    return [
        {"county_fips": fips, "year": y, "payer": payer, "cause": "all", COUNT: n}
        | {TOTAL: total}
        for y, (total, n) in series.items()
    ]


PINS = [
    *(
        pay.state_pin(2024, p, **{COUNT: n, TOTAL: STATE_2024["all"]})
        for p, n in STATE_2024.items()
        if p != "all"
    ),
    *(pay.state_pin(y, "peachcare", **{COUNT: n}) for y, n in PEACHCARE_VISITS.items()),
    # All visits (the "all" entries) are the denominator on any payer's row.
    *(
        pay.state_pin(y, "medicaid", **{TOTAL: n})
        if p == "all"
        else pay.state_pin(y, p, **{COUNT: n})
        for (p, y), n in SHIFTS.items()
    ),
    *(
        {
            "county_fips": FULTON,
            "year": y,
            "payer": "medicaid",
            "cause": "all",
            TOTAL: n,
        }
        for y, n in FULTON_VISITS.items()
    ),
    *(pay.state_pin(y, "medicaid", CLRD, **{TOTAL: n}) for y, n in CLRD_VISITS.items()),
    *_county_pins(COBB, "self_pay", COBB_SELF_PAY),
    *_county_pins(DOUGHERTY, "other", DOUGHERTY_OTHER),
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


def blocks_by_county() -> dict[str, list[tuple[int, int]]]:
    """``CODING_BLOCKS`` by county: each county's runs of flagged years."""
    return pay.blocks_by_county(CODING_BLOCKS)


def coding_blocks(gold: pl.DataFrame, names: dict[str, str]) -> dict:
    """The county-years ``_payer``'s screen flags, checked against
    ``CODING_BLOCKS`` (decision 9), and the share of each statewide swing in
    ``CLUSTER_SWINGS`` that the cluster year's flagged counties make."""
    flagged = pay.flag_coding_blocks(
        pay.screen_rows(gold, PAYER_TOPIC),
        PAYER_TOPIC,
        points=SCREEN_POINTS,
        min_events=SCREEN_MIN_VISITS,
    )
    pay.check_coding_blocks(pay.blocks_by_year(flagged, names), CODING_BLOCKS)
    by_name = {v: k for k, v in names.items()}

    def visits(year: int, payer: str, counties: tuple[str, ...] | None) -> int:
        cond = (
            (pl.col("year") == year)
            & (pl.col("cause") == "all")
            & (pl.col("payer") == payer)
        )
        if counties is None:
            cond = cond & pl.col("county_fips").is_null()
        else:
            cond = cond & pl.col("county_fips").is_in([by_name[c] for c in counties])
        return int(gold.filter(cond)[COUNT].sum())

    parts = {}
    for cluster, payer, y0, y1 in CLUSTER_SWINGS:
        counties = CODING_BLOCKS[cluster]
        state = visits(y1, payer, None) - visits(y0, payer, None)
        part = (visits(y1, payer, counties) - visits(y0, payer, counties)) / state
        parts[f"cluster_{cluster}_part_of_{payer}_{y0}_{y1}"] = round(part, 2)
    by_county = blocks_by_county()
    for name in LONG_RUNS:
        if max(b - a for a, b in by_county[name]) < 4:
            raise ValueError(f"{name}'s longest coding-block run is short: revisit")
    return {
        "county_payer_years": flagged.height,
        "county_years": sum(len(c) for c in CODING_BLOCKS.values()),
        "counties": len(by_county),
        **parts,
    }


def _share(state: pl.DataFrame, payer: str, year: int) -> float:
    """Georgia's share of all-cause visits for one payer and year."""
    return float(
        state.filter((pl.col("payer") == payer) & (pl.col("year") == year))[
            KEY_METRIC
        ].item()
    )


# The statewide shares the prose quotes (decision 8), computed from gold.
STATE_SHARES = (
    ("medicaid", (2002, 2003, 2005, 2006, 2008, 2010, 2023, 2024)),
    ("private_insurance", (2005, 2006, 2008, 2010, 2022, 2025)),
    ("self_pay", (2020, 2023)),
    ("other", (2006, 2007)),
)


def facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest."""
    pay.assert_pins(gold, PINS, KEY_METRIC)
    firsts = pay.first_years_with_events(gold, PAYER_TOPIC)
    late = {p: y for p, y in firsts.items() if y > EXPECTED_YEARS[0]}
    if late != {"peachcare": PEACHCARE_FROM}:
        raise ValueError(f"payers first recorded after {FIRST_YEAR} moved: {late}")
    state = _state_all_causes(gold)
    peach_after = state.filter(
        (pl.col("payer") == "peachcare") & (pl.col("year") > 2007)
    )[COUNT]
    unknown = (
        state.filter(pl.col("payer") == "unknown")
        .select("year", KEY_METRIC)
        .sort("year")
    )
    lo_year, hi_year = UNKNOWN_LOW_YEARS
    low = unknown.filter(pl.col("year").is_between(lo_year, hi_year))[KEY_METRIC]
    early = unknown.filter(pl.col("year") < lo_year)[KEY_METRIC]
    late_unknown = unknown.filter(pl.col("year") > hi_year)[KEY_METRIC]
    if (
        float(low.max()) >= UNKNOWN_LOW_MAX
        or float(early.min()) < 1.5 * UNKNOWN_LOW_MAX
        or float(late_unknown.min()) < 1.5 * UNKNOWN_LOW_MAX
    ):
        raise ValueError(f"unknown payer's share moved: {unknown}")
    # The largest unknown share of a county's visits (all causes): where payer
    # recording failed most.
    dim = load_counties_dimension()
    names = dict(zip(dim["county_fips"], dim["county_name"], strict=True))
    counties = gold.filter(
        pl.col("county_fips").is_not_null() & (pl.col("cause") == "all")
    )

    def _top_unknown(cond: pl.Expr) -> dict:
        row = (
            counties.filter((pl.col("payer") == "unknown") & cond)
            .sort(
                [KEY_METRIC, "year", "county_fips"],
                descending=[True, False, False],
                nulls_last=True,
            )
            .row(0, named=True)
        )
        keys = ("year", "county_fips", KEY_METRIC, COUNT, TOTAL)
        return {"county": names[row["county_fips"]], **{k: row[k] for k in keys}}

    # County ranges of the Medicaid and self-pay shares in 2024 (all causes),
    # leaving out the year's coding-block counties (decision 9: Fannin's
    # unknown 50.5% would otherwise set Medicaid's minimum).
    blocked_2024 = [k for k, v in names.items() if v in CODING_BLOCKS[2024]]
    ranges = {}
    for payer in ("medicaid", "self_pay"):
        sub = counties.filter(
            (pl.col("payer") == payer)
            & (pl.col("year") == 2024)
            & ~pl.col("county_fips").is_in(blocked_2024)
        ).sort(KEY_METRIC, "county_fips")
        lo, hi = sub.row(0, named=True), sub.row(-1, named=True)
        ranges[payer] = {
            "min": round(lo[KEY_METRIC], 6),
            "min_county": names[lo["county_fips"]],
            "max": round(hi[KEY_METRIC], 6),
            "max_county": names[hi["county_fips"]],
        }
    zero = pay.zero_denominator_rows(gold, PAYER_TOPIC)
    if zero["rows"] != zero["share_nulls"]:
        raise ValueError(f"NULL shares are not exactly the zero denominators: {zero}")
    shares_2024 = {
        p: round(s, 6) for p, s in pay.state_shares(gold, PAYER_TOPIC, 2024).items()
    }
    out = {
        "state_shares_2024": shares_2024,
        "state_shares_quoted": {
            payer: {str(y): round(_share(state, payer, y), 6) for y in years}
            for payer, years in STATE_SHARES
        },
        "first_year_with_visits": firsts,
        "peachcare_after_2007_min": int(peach_after.min()),
        "peachcare_after_2007_max": int(peach_after.max()),
        "unknown_share_by_year": {str(y): round(s, 5) for y, s in unknown.iter_rows()},
        "unknown_share_before_2012_min": round(float(early.min()), 6),
        "unknown_share_before_2012_max": round(float(early.max()), 6),
        "unknown_share_2012_2018_max": round(float(low.max()), 6),
        "unknown_share_from_2019_min": round(float(late_unknown.min()), 6),
        "unknown_share_from_2019_max": round(float(late_unknown.max()), 6),
        "top_county_unknown": _top_unknown(pl.lit(True)),
        "top_county_unknown_from_2012": _top_unknown(pl.col("year") >= lo_year),
        "county_share_ranges_2024": ranges,
        "zero_denominator": zero,
        "coding_blocks": coding_blocks(gold, names),
    }
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Emergency Room Visits by Payer (OASIS Detailed Causes, Nested)"
SUMMARY = (
    "Each payer's share of emergency room visits not ending in admission "
    "(Medicaid, Medicare, private, self-pay, PeachCare, other, unknown) by "
    f"principal diagnosis, Georgia and its counties, {YEARS_TEXT} (DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/er"
# What a visit is, for the limitations lead (inside Data Talk's cut, with the
# pointer to the discharge payers; decision 2).
SCOPE = (
    "ER visits of Georgia residents not ending in admission (admitted visits "
    f"are in {DISCHARGE_PAYER_TOPIC})"
)
CODING_CLAUSE = "Some county-years reflect a hospital's payer coding."
# The ER counterpart of _hospital.COVERAGE_SENTENCE (a discharge), from
# OASIS's DefMorb.html (decision 2).
COVERAGE_SENTENCE = (
    "An ER visit is one visit to the emergency room of a non-federal hospital in "
    "Georgia, by the patient's county of residence, that did not end in an "
    "inpatient admission: OASIS counts a patient seen in the ER and admitted as "
    "a hospital discharge (hospital_discharges_by_cause, with payers in "
    f"{DISCHARGE_PAYER_TOPIC}) and keeps the two mutually exclusive, so no visit "
    "is counted in both. Visits of Georgia residents to other states' hospitals "
    "are not counted, so counties near another state's hospitals have few visits "
    "and their shares describe only the visits counted."
)


def _pct(x: float) -> str:
    return f"{x:.1%}"


def _part(p: float) -> str:
    """A cluster's part of a statewide swing; above 1 where the rest of
    Georgia moved the other way."""
    return f"{p:.0%}" if p <= 1 else f"more than all ({p:.0%})"


def _names(names: list[str] | tuple[str, ...]) -> str:
    """'A', 'A and B', 'A, B and C'."""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def description_text(f: dict) -> str:
    s, r = f["state_shares_2024"], f["county_share_ranges_2024"]
    return (
        "Payer mix of emergency room visits of Georgia residents that did not end "
        "in an inpatient admission: each payer's share of the visits, by the "
        "primary payer the hospital recorded (Medicaid, Medicare, private "
        "insurance, self-pay, PeachCare, all other payers, unknown) and by "
        "principal diagnosis in Georgia DPH OASIS's Detailed cause list, nested "
        f"({NUM_GROUPS} cause groups and the {NUM_CHILDREN} causes listed within "
        f"them, plus all causes). Georgia and each of its 159 counties, {YEARS_TEXT}"
        ": the payer's share of the visits (key metric, our calculation), the "
        "payer's visits and all visits of the place, year and cause. A visit that "
        "ends in admission is counted only as a hospital discharge (its payer is "
        f"in {DISCHARGE_PAYER_TOPIC}): OASIS keeps the two mutually exclusive. "
        f"Georgia 2024, all causes: private insurance "
        f"{_pct(s['private_insurance'])}, Medicaid {_pct(s['medicaid'])}, "
        f"Medicare {_pct(s['medicare'])}, self-pay {_pct(s['self_pay'])}; by "
        f"county Medicaid runs from {_pct(r['medicaid']['min'])} "
        f"({r['medicaid']['min_county']}) to {_pct(r['medicaid']['max'])} "
        f"({r['medicaid']['max_county']}) and self-pay from "
        f"{_pct(r['self_pay']['min'])} ({r['self_pay']['min_county']}) to "
        f"{_pct(r['self_pay']['max'])} ({r['self_pay']['max_county']}), leaving "
        f"out {_names(CODING_BLOCKS[2024])}, whose 2024 shares reflect payer "
        "coding (limitations). Use it for who pays for ER visits, overall or for "
        "one condition. For ER visit rates, comparisons across places, race and "
        f"sex use {RATE_TOPIC_NAME}, whose visits are this topic's {TOTAL}: never "
        "add across the two."
    )


def shifts_sentence(f: dict) -> str:
    """Decision 8: the statewide payer shifts, Georgia's shares of visits."""
    q = {
        p: {int(y): v for y, v in d.items()}
        for p, d in f["state_shares_quoted"].items()
    }
    md, pv, sp, ot = q["medicaid"], q["private_insurance"], q["self_pay"], q["other"]
    sh = SHIFTS
    return (
        "Statewide shifts between payers (Georgia's shares of visits): Medicaid is "
        f"{_pct(md[2002])} in {FIRST_YEAR}, the module's first year, and "
        f"{_pct(md[2003])} in 2003 ({sh[('medicaid', 2002)]:,} and "
        f"{sh[('medicaid', 2003)]:,} visits), as Fulton's visits rise from "
        f"{FULTON_VISITS[2002]:,} to {FULTON_VISITS[2003]:,} (probably visits "
        f"missing in {FIRST_YEAR}, our reading). In 2006 Medicaid falls "
        f"({_pct(md[2005])} to {_pct(md[2006])}) and private insurance rises "
        f"({_pct(pv[2005])} to {_pct(pv[2006])}) as PeachCare appears, the year "
        "Georgia moved most Medicaid and PeachCare members into managed-care plans "
        "(Georgia Families; the link is our reading). In 2007 self-pay jumps from "
        f"{sh[('self_pay', 2006)]:,} visits to {sh[('self_pay', 2007)]:,} and "
        f"falls back to {sh[('self_pay', 2008)]:,} in 2008 (the county coding "
        f"blocks below), and all other payers rise from {_pct(ot[2006])} to "
        f"{_pct(ot[2007])} and stay higher. From 2008 to 2010 private insurance "
        f"falls ({_pct(pv[2008])} to {_pct(pv[2010])}) and Medicaid rises "
        f"({_pct(md[2008])} to {_pct(md[2010])}; the recession, our reading). In "
        f"2020 visits fall from {sh[('all', 2019)]:,} to {sh[('all', 2020)]:,} "
        f"(COVID-19), and Medicaid loses the most ({sh[('medicaid', 2019)]:,} "
        f"to {sh[('medicaid', 2020)]:,}). Self-pay falls from {_pct(sp[2020])} in 2020 "
        f"to {_pct(sp[2023])} in 2023, while Medicaid's pandemic continuous "
        f"enrollment lasted, and Medicaid falls from {_pct(md[2023])} in 2023 to "
        f"{_pct(md[2024])} in 2024 ({sh[('medicaid', 2023)]:,} to "
        f"{STATE_2024['medicaid']:,} visits; {sh[('medicaid', 2025)]:,} in "
        f"{NEWEST_YEAR}) after it ended, as private insurance rises from "
        f"{_pct(pv[2022])} in 2022 to {_pct(pv[NEWEST_YEAR])} in {NEWEST_YEAR} "
        f"({sh[('private_insurance', 2022)]:,} to "
        f"{sh[('private_insurance', NEWEST_YEAR)]:,} visits; our reading of both)."
    )


def coding_blocks_sentence(b: dict) -> str:
    """Decision 9: the county-years whose shares reflect payer coding."""
    by_county = blocks_by_county()
    listed = "; ".join(
        f"{name} {', '.join(pay.run_text(r) for r in runs)}"
        for name, runs in by_county.items()
    )
    longest = {
        name: max(by_county[name], key=lambda r: r[1] - r[0]) for name in LONG_RUNS
    }
    newest = CODING_BLOCKS[NEWEST_YEAR]
    c, d = COBB_SELF_PAY, DOUGHERTY_OTHER
    cobb = {y: n / total for y, (total, n) in c.items()}
    dough = {y: n / total for y, (total, n) in d.items()}
    return (
        f"In {b['county_years']} county-years ({b['counties']} counties) a "
        "payer's share sits far from the county's usual level, mostly for one to a "
        "few years before it returns, which probably reflects one hospital's payer "
        "coding, not the county's payer mix (our reading; a payer's share more "
        f"than {SCREEN_POINTS * 100:.0f} points from the county's own median over "
        f"the years, with {SCREEN_MIN_VISITS} or more visits). Cobb 2007: "
        f"self-pay {_pct(cobb[2007])} of {c[2007][0]:,} visits, against "
        f"{_pct(cobb[2006])} in 2006 and {_pct(cobb[2008])} in 2008; the "
        f"{len(CODING_BLOCKS[2007])} counties flagged in 2007 make "
        f"{_part(b['cluster_2007_part_of_self_pay_2006_2007'])} of Georgia's 2007 "
        f"rise in self-pay and {_part(b['cluster_2007_part_of_self_pay_2007_2008'])}"
        f" of its 2008 fall. Dougherty 2016: all other payers {_pct(dough[2016])} of "
        f"{d[2016][0]:,} visits, against {_pct(dough[2015])} in 2015 and "
        f"{_pct(dough[2017])} in 2017; the {len(CODING_BLOCKS[2016])} counties "
        f"flagged in 2016 make {_part(b['cluster_2016_part_of_other_2015_2016'])} "
        "of Georgia's 2016 rise in all other payers and "
        f"{_part(b['cluster_2016_part_of_other_2016_2017'])} of its 2017 fall, and "
        f"the 2022 counties {_part(b['cluster_2022_part_of_other_2022_2023'])} of "
        "its 2023 fall. Some runs last years ("
        f"{', '.join(f'{n} {pay.run_text(r)}' for n, r in longest.items())}), and "
        f"those flagged in {NEWEST_YEAR} ({_names(newest)}) may not have ended. "
        f"All of them: {listed}. Compare a county's shares across years with care."
    )


def peachcare_sentence(f: dict) -> str:
    """Decision 7, worded as in the discharge topic."""
    p = PEACHCARE_VISITS
    return (
        "peachcare (PeachCare for Kids, which began covering children in 1998) has "
        f"no visit in any place before {PEACHCARE_FROM}, so it has no rows then "
        f"(not recorded, so no value can exist), then {p[2006]:,} in Georgia in "
        f"2006, {p[2007]:,} in 2007 and "
        f"{f['peachcare_after_2007_min']:,}-{f['peachcare_after_2007_max']:,} a "
        "year after: hospitals rarely record it as the primary payer, and its "
        "visits are probably counted under other payers (our reading)."
    )


def unknown_sentence(f: dict) -> str:
    top, top_late = f["top_county_unknown"], f["top_county_unknown_from_2012"]
    lo_year, hi_year = UNKNOWN_LOW_YEARS
    return (
        f"Unknown payer is {_pct(f['unknown_share_before_2012_min'])}-"
        f"{_pct(f['unknown_share_before_2012_max'])} of Georgia's visits a year "
        f"before {lo_year}, at most {f['unknown_share_2012_2018_max']:.2%} in "
        f"{lo_year}-{hi_year} and {_pct(f['unknown_share_from_2019_min'])}-"
        f"{_pct(f['unknown_share_from_2019_max'])} from {hi_year + 1}, but up to "
        f"{_pct(top[KEY_METRIC])} of a county's ({top['county']} {top['year']}; "
        f"from {lo_year} at most {_pct(top_late[KEY_METRIC])}, {top_late['county']} "
        f"{top_late['year']}), which lowers every other payer's share there."
    )


REPORTING_GAPS_SENTENCE = (
    f"{RATE_TOPIC_NAME} names the county-years whose visits drop for one year "
    "(missing hospital records, our reading): there a county's shares describe "
    "only the visits reported."
)


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut,
    checked by :func:`check_limitations_cut`)."""
    return (
        f"{pay.limitations_lead(EVENT, SCOPE, RATE_TOPIC_NAME)} {CODING_CLAUSE} "
        f"Causes nest: never add them. {peachcare_sentence(f)} "
        f"{shifts_sentence(f)} {coding_blocks_sentence(f['coding_blocks'])} "
        f"{unknown_sentence(f)} {pay.CODING_CAUTION} {COVERAGE_SENTENCE} "
        f"{REPORTING_GAPS_SENTENCE} {hosp.ICD10CM_SENTENCE}, 2015 mixing both; "
        f"{NO_ICD10CM_CAUSE} has no rows from {hosp.NO_ICD10CM_FROM} (P20-P21, "
        "codes ICD-10-CM does not have, so no visit can carry it), and sids is 0 "
        f"in every place from 2016 ({ZERO_FROM_2016['sids']}), so its shares from "
        "2016 are NULL. There is no payer total row: "
        f"{TOTAL} is every visit of the place, year and cause. A share "
        "is NULL only where the place had no visits for the cause in the year. "
        f"{NEWEST_YEAR}, the newest year, was added to OASIS on "
        f"{NEWEST_YEAR_ADDED}; OASIS marks no year provisional. Counties add up to "
        f"Georgia. {pay.RATES_NOT_SERVED_SENTENCE} Also not served: OASIS's "
        "deduplicated measures (people rather than visits), significance flags "
        "and percents. tract_geoid is always NULL."
    )


def check_limitations_cut(limitations: str) -> str:
    """Stop unless what Data Talk reads of ``limitations``
    (``_truncate_at_sentence`` at 500 characters, cut at the last full stop)
    says: our calculation, visits not people, unknown payer in the
    denominator, where the rates are, where admitted visits are, and the
    coding-block clause (``src/etl/health/CLAUDE.md``)."""
    from src.datatalk.answerer import _truncate_at_sentence

    cut = _truncate_at_sentence(limitations, 500)
    needles = (
        "Our calculation",
        "not people",
        "Unknown payer is in the denominator",
        RATE_TOPIC_NAME,
        DISCHARGE_PAYER_TOPIC,
        CODING_CLAUSE,
    )
    missing = [n for n in needles if n not in cut]
    if missing:
        raise ValueError(f"limitations: {missing} fall outside Data Talk's cut")
    return cut


def usage_text() -> str:
    return (
        f"Look up payer mix with {KEY_METRIC}: the payers (seven from "
        f"{PEACHCARE_FROM}, six before) for one place, year and cause (pin "
        "cause = 'all' for every visit), or one payer over time. "
        f"There is no payer total row: {TOTAL} is every visit. Combine places or "
        f"years within one payer and cause by adding counts: SUM({COUNT}) / "
        f"SUM({TOTAL}), never an average of shares. {COUNT} adds up across the "
        f"payers to {TOTAL}, which repeats on every payer row, so never sum it "
        "across payers. Causes nest, so never sum across causes; compare causes "
        "only within one level. These are visits, not people, and leave out "
        f"visits that ended in admission ({DISCHARGE_PAYER_TOPIC} has their "
        f"payers). {RATE_TOPIC_NAME} counts the same visits (its {COUNT} equals "
        f"this topic's {TOTAL}) and has the rates, race and sex: never add "
        f"figures across the two. peachcare has rows from {PEACHCARE_FROM}. Read "
        "directly with DuckDB over Parquet."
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
            "description": f"Calendar year of the visit, {YEARS_TEXT}.",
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
            # The ER description and glosses, shared with the cause topic
            # (decision 3).
            "description": hosp.cause_description(CAUSES, "er"),
        },
        pay.payer_column(
            "the hospital recorded for the visit", hosp.HOSPITAL_DEFINITIONS_URL
        ),
        pay.share_column(
            MEASURE,
            EVENT,
            "Share of ER Visits",
            pay.share_null_meaning(f["zero_denominator"], EVENT),
            (
                f"Georgia 2024, all causes: private_insurance "
                f"{s['private_insurance']:.4f}, medicaid {s['medicaid']:.4f}, "
                f"medicare {s['medicare']:.4f}, self_pay {s['self_pay']:.4f}, other "
                f"{s['other']:.4f}, unknown {s['unknown']:.4f}, peachcare "
                f"{s['peachcare']:.4f}."
            ),
        ),
        pay.count_column(
            MEASURE,
            EVENT,
            (
                "ER visits that did not end in admission: a person who visits "
                "twice counts twice."
            ),
        ),
        pay.total_column(MEASURE, EVENT),
    ]


# =============================================================================
# 6. Quality checks (§15b)
# =============================================================================


def _zero_from_2016_check(cause: str, why: str) -> dict:
    return {
        "name": f"{cause}_zero_from_2016",
        "description": (
            f"{cause} ({why}) has no visits from 2016, so its shares are NULL; a "
            "re-pull that fills it must revisit the prose."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE cause = '{cause}' "
            f"AND year >= 2016 AND ({TOTAL} <> 0 OR {KEY_METRIC} IS NOT NULL)"
        ),
        "mustBe": 0,
    }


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
        *(_zero_from_2016_check(c, why) for c, why in ZERO_FROM_2016.items()),
        {
            "name": "covid_19_zero_before_2020",
            "description": "covid_19 has no visits before 2020.",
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
        "description": "Payer mix of Georgia's ER visits, latest year, all causes",
        "query": (
            f"SELECT payer, {KEY_METRIC}, {COUNT}, {TOTAL} FROM {TOPIC} WHERE "
            f"year = {NEWEST_YEAR} AND county_fips IS NULL AND cause = 'all' "
            f"ORDER BY {KEY_METRIC} DESC"
        ),
    },
    {
        "description": "Medicaid's share of each county's ER visits, latest year",
        "query": (
            f"SELECT county_fips, {KEY_METRIC}, {COUNT}, {TOTAL} FROM {TOPIC} WHERE "
            f"year = {NEWEST_YEAR} AND county_fips IS NOT NULL AND cause = "
            f"'all' AND payer = 'medicaid' ORDER BY {KEY_METRIC} DESC"
        ),
    },
    {
        "description": "Who pays for asthma ER visits in Georgia, over time",
        "query": (
            f"SELECT year, payer, {KEY_METRIC} FROM {TOPIC} WHERE county_fips IS "
            "NULL AND cause = 'asthma' ORDER BY year, payer"
        ),
    },
]


def emit_contract(f: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    limitations = limitations_text(f)
    check_limitations_cut(limitations)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(f),
        title=TITLE,
        summary=SUMMARY,
        columns=column_specs(f),
        source=(
            f"{rt.SOURCE}, Emergency Room Visits by payor (OASIS Detailed Causes; "
            "Georgia Hospital Association billing data)"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations,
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
                    "causes listed in it and all contains every visit, so visits "
                    "summed across causes count the same visits more than once."
                ),
            },
            pay.payer_non_additive(MEASURE, EVENT),
        ],
        partitions=[pay.payer_partition(PAYER_TOPIC, EVENT)],
        search_aliases={
            "en": [
                "who pays ER visits",
                "ER visits by insurance",
                "emergency room insurance",
                "medicaid ER visits",
                "medicare ER visits",
                "uninsured ER visits",
                "self-pay ER visits",
                "private insurance ER",
                "ER medical bills",
                "ER payer mix",
            ],
            "es": [
                "quién paga urgencias",
                "seguro en emergencias",
                "urgencias con medicaid",
                "urgencias sin seguro",
                "urgencias con medicare",
                "emergencias por seguro",
                "seguro médico urgencias",
                "asegurados y sin seguro",
                "pago particular urgencias",
                "cobertura en emergencias",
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

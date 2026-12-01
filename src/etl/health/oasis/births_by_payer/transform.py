"""Transform OASIS births by payer into births_by_payer.

Each payer's share of live births to Georgia-resident mothers, by the payer
recorded on the birth certificate (Medicaid, Medicare, private insurance,
self-pay, PeachCare, all other payers, unknown), for Georgia and its 159
counties, 2008-2025: the payer's share of the births (key metric, our
calculation), the payer's births and all births of the place and year.
2000-2007 are not served (decision 7): payer was not recorded or mostly
unknown before the 2007 certificate; the births of every year are in
``births``. There is no ``all`` payer row (decision 13): the all-payer
count is the denominator on every payer row.

Bronze: the shared directory ``data/bronze/health/oasis/dtt_birth`` (the
Births module's GetData responses: the ``payer`` request, one response a
year, and the ``none`` request for a cross-check), this topic's ``bronze:``
field. The OASIS payer helper ``src/etl/health/oasis/_payer.py`` does the
reading (through ``_rate_topic``'s public decoder, which reads only the first
of the two value copies the births module returns), the payer mapping, every
summary-row and partition cross-check, the share and the gold finish, with
``causes=None``; ``_births.py`` supplies the shared births constants and the
scope sentence. Neither is edited here. This file supplies the births checks
(the ``births`` gold, OASIS's payer birth rates), the pins, facts, the
births-worded contract prose, the coding-block screen's thresholds and
pinned set (the screen is ``_payer``'s) and the births quality checks.

Measure-family verdict (§2a; the bronze report's Measure-Family Assessment,
family 1, "live birth", whose payer rows go in this topic, decided by Shane
2026-10-27): the payer's share, the payer's births and all births measure the
same event, the live birth; the two counts are the share's numerator and
denominator. OASIS's payer birth "rates" are not served (each divides by the
same females as the all row: checked, decision 6), nor are the other
families' measures (birth outcomes, prenatal care, ...), which have their own
topics.

Key metric (§4c; decided by Shane 2026-10-27, binding): ``pct_of_births``
(``proportion``) = ``num_births`` / ``num_births_all_payers``, the payer's
births over all births of the same place and year, with both counts as its
``metric_component`` numerator and denominator. The denominator includes
unknown payer, so the payers' shares add to 1; a zero denominator gives NULL
(none occurs: every place has births in every year, checked).

Decisions (the run report lists each as made here):

1. **Years 2008-2025** (``PayerTopic.first_year`` 2008; decision 7 says
   why not 2000-2007). 2025 was added to OASIS on 2026-04-30; OASIS marks no
   year provisional.
2. **Grain:** place x year x payer (160 x 5-7 payers a year: decisions 8
   and 13). No cause list and no ``demographic``: payer is never crossed with
   race or the mother's age (one request per breakdown). ``payer`` has no
   total and is additive for ``num_births`` (the payers add up to
   ``num_births_all_payers``, checked exactly on every row of every
   response) but not for ``num_births_all_payers``, which repeats on every
   payer row (``non_additive`` scoped to it).
3. **The payer list is pinned** (``_payer.PAYER_CODES``): the page's
   ``payor.json``, every request and every response carry the same eight
   labels in every year; any other label stops the run.
4. **OASIS never suppresses a birth count** (``_payer.check_counts`` stops
   otherwise), so the share undoes no suppression and the counts are never
   NULL.
5. **The denominator is the births topic's counts,** checked two ways on
   every run: OASIS's ``All Payors`` row equals the ``none`` response for
   every place and year (``check_none``), and ``num_births_all_payers``
   equals the ``births`` gold (``demographic = 'all'``, ``mother_age =
   'all'``, ``num_births``) for all 2,880 place-years served
   (:func:`check_all_rows_match_births`; the run stops on any mismatch, or if
   the births gold is missing). Never add across the two topics
   (description, usage, limitations).
6. **OASIS's payer birth rates are invalid** (src/etl/health/CLAUDE.md,
   "Demographics"): every published payer rate equals the all row's rate x
   the payer's births / all births, so each divides by the all row's females
   (10-55), checked on every published rate of every year
   (:func:`check_payer_rates`). Not served; no population column.
7. **The topic starts in 2008** (orchestrator decision of 2026-10-29,
   reversible, recorded for Shane; the review's HIGH judgment item, option
   a). Before 2008 the shares are not payer mix: in 2000-2004 OASIS records
   a birth's payer only as Medicaid or unknown (every other payer 0 in every
   place); in 2005-2006 every birth is unknown payer; in 2007 75.5% of
   Georgia's births are unknown payer, the year OASIS says Georgia
   introduced the 2003 revision of the birth certificate (mid-2007; the link
   to payer is our reading). From 2008 every payer the certificate offers is
   recorded, unknown falling from 23.5% (2008) to under 1% (from 2015).
   :func:`check_dropped_years` still decodes the 2000-2007 payer responses on
   every run, checks that era structure (a re-pull that fills those years
   stops the run, to revisit the start) and records their rows as filtered
   with the reason. Their births stay in ``births`` (every year 2000-2025);
   said inside Data Talk's cut. The served years' payers are pinned
   (:func:`payers_recorded`, :func:`check_payer_eras`).
8. **Medicare and PeachCare only where recorded** (the 2003 standard
   certificate has no box for either; our reading): Medicare has births only
   in 2013 (13) and 2014 (4), PeachCare only in 2013 (63), 2014 (33) and 2016
   (615); 0 in every place in every other year. Their rows of the other
   years are dropped (Shane, 2026-10-29, decision 5a: drop a row when no
   value can exist; ``_payer.birth_payer_rules``, the years pinned in
   ``_payer.BIRTH_PAYERS_RECORDED_IN``), each proved to be 0 and recorded as
   filtered.
9. **County payer-coding blocks** (the payer topics' screen, adapted): a
   payer's share more than 25 points from the county's own median over
   2008-2025, in a county-year with at least 100 births, or at least 25
   births for unknown payer. The minimum is 100 births, not the hospital
   topics' 300 stays or visits: births per county are far fewer (300 would
   screen 44% of 2008-2025 county-years, 100 screens 83%), and a 25-point
   departure at 100 births is still 5 binomial standard errors. Unknown
   payer gets the lower floor (orchestrator decision of 2026-10-29, the
   review's judgment call 4): small counties' unknown departures are as
   clear-cut (59-94% unknown against a county median of 0 in Baker, Calhoun
   and Clay 2008-2012 and Randolph 2010-2012). 129 county-years in 45
   counties, each classified by :func:`block_kinds`: 94, all in 2008-2012,
   are payer not recorded (Terrell 2010: every birth unknown); 19 in
   2009-2013 are swaps into all other payers (Sumter 2011: 72.0%); Early
   2008 is a Medicaid jump; and 15 from 2020 are five counties' all other
   payers falling under 10% as Medicaid or private insurance rises. Kept as
   published (no mask); the set and the kinds are pinned (``CODING_BLOCKS``,
   :func:`coding_blocks`), listed in ``limitations`` and named by a short
   clause inside Data Talk's cut. The description's county ranges leave out
   the newest year's coding-block counties.
10. **No rate columns and no population** (decision 6).
11. **Pinned figures**: every number the prose quotes is pinned (``PINS``)
    or computed from gold and checked (:func:`facts`).
12. **Births-worded contract text.** ``_payer``'s column, null-meaning,
    non-additive and limitations helpers say "of the place, year and cause"
    and "never sum across causes", and its coding caution names hospitals and
    Medicare Advantage; this file writes births-worded versions (and rewords
    the one cause phrase in ``share_quality_checks``), and
    :func:`check_births_wording` stops the run if any contract text names a
    cause or a hospital.

13. **No ``all`` payer row** (Shane, 2026-10-29, decision 5b): its share was
    always 1 and its count is ``num_births_all_payers``, already on every
    payer row (``_payer.read_year`` drops it, recorded as filtered). The
    births-gold check and the pins on all births read that column.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read; each response goes through the shared decoder (``_dtt.decode``
via ``_rate_topic.decode_file``), which raises unless the value count is
exactly rows x measures and checks the module's repeated copy against the
first. Rows per response are on the manifest (``files_processed``); every
decoded row not carried to gold (OASIS's summary rows) is recorded as
filtered with its reason. There is no column rename (the measure is projected
by name; ``decode_file`` stops if it is missing).

Memory: one response is decoded at a time (``_payer.build_gold``); the gold
is 15,200 rows.

Dedup tie-break: a documented no-op. Each (year, place, payer) is built once
from one response row; ``sort_col`` = ``num_births`` would keep the
published count if a key ever repeated, and the collision guard runs first
(``_payer.finish_year``).

§4b masks: none. Counts are whole and >= 0 and the share is in [0, 1] by
construction (count <= all-payer count, checked). The years before 2008 are
left out whole (decision 7), not masked.

Quality checks authored (§15b): the share formula; NULL share exactly on a
zero denominator; no total row; the denominator the same on every payer
row; the payers add to it (counts, every payer of the year present) and to
1 (shares); count <= all-payer count; counties add to Georgia; no medicare
row outside 2013-2014 and no peachcare row outside 2013, 2014 and 2016;
tract_geoid NULL; year >= 2008 (all ``_payer.share_quality_checks``); the
full grid of each year; every place has births every year; Georgia's
unknown under 1% from 2015.

Usage:
    uv run python -m src.etl.health.oasis.births_by_payer.transform
"""

from __future__ import annotations

import gc
import logging
import re
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _births as bh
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

TOPIC = "births_by_payer"
BIRTHS_TOPIC = "births"  # the rate topic over the same births
BRONZE_DIR = bh.BIRTH_DIR
GOLD_DIR = Path("data/gold/health/births_by_payer")
BIRTHS_GOLD_DIR = Path("data/gold/health/births")

# Served years: from MIX_FROM (decisions 1 and 7); a new year stops the run
# until the dated prose (2025 is the newest year) is updated. The years
# bronze holds before it are read only by check_dropped_years.
MIX_FROM = 2008
EXPECTED_YEARS = tuple(y for y in bh.EXPECTED_YEARS if y >= MIX_FROM)
DROPPED_YEARS = tuple(y for y in bh.EXPECTED_YEARS if y < MIX_FROM)
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
FIRST_YEAR = EXPECTED_YEARS[0]
NEWEST_YEAR = EXPECTED_YEARS[-1]
DROPPED_REASON = (
    "year_before_2008_payer_not_recorded_or_mostly_unknown_before_the_2007_"
    "birth_certificate"
)

MEASURE = pay.PayerMeasure(
    count=bh.BIRTHS_MEASURE,  # "Births"
    count_col=bh.BIRTHS_COL,  # "num_births"
    share_col="pct_of_births",
)
KEY_METRIC = MEASURE.share_col
COUNT = MEASURE.count_col
TOTAL = MEASURE.total_col  # "num_births_all_payers"
EVENT = "births"
PAYER_TOPIC = pay.PayerTopic(
    module=bh.MODULE,
    bronze_dir=BRONZE_DIR,
    measure=MEASURE,
    causes=None,
    first_year=FIRST_YEAR,
    # Decision 8 (Shane's decision 5a): no rows where the payer could not be
    # recorded.
    drop=pay.birth_payer_rules(EXPECTED_YEARS),
)
RATE_MEASURE = "Birth Rate"  # read only for the decision 6 check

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
# 3. Recording eras and pinned figures (Georgia unless a FIPS is given). A
#    re-pull that moves one stops the run.
# =============================================================================

# Decision 7: the recording eras of the years not served (every other payer
# is 0 in every place), checked on bronze by check_dropped_years. From
# MIX_FROM the certificate's payers are all recorded.
MEDICAID_ONLY = (2000, 2004)  # medicaid or unknown
NOT_RECORDED = (2005, 2006)  # unknown only
TRANSITION_YEAR = 2007  # the 2003-revision certificate, mid-2007 (OASIS)
TRANSITION_UNKNOWN_MIN = 0.5  # unknown is most of the transition year's births
CERTIFICATE_PAYERS = ("medicaid", "private_insurance", "self_pay", "other", "unknown")
# Georgia's births in the years not served (bronze, decision 7): all births,
# medicaid's in the Medicaid-only era, unknown's in the transition year.
DROPPED_ALL_BIRTHS = {2000: 132_286, 2004: 138_561, 2005: 140_903, 2007: 150_804}
DROPPED_MEDICAID_BIRTHS = {2000: 56_171, 2004: 72_048}
DROPPED_UNKNOWN_BIRTHS = {2005: 140_903, 2006: 148_403, 2007: 113_837}
# Decision 8: the only births of the two payers the certificate has no box
# for (Georgia, all places); their years are _payer's pin.
MEDICARE_BIRTHS = {2013: 13, 2014: 4}
PEACHCARE_BIRTHS = {2013: 63, 2014: 33, 2016: 615}
if {
    "medicare": tuple(MEDICARE_BIRTHS),
    "peachcare": tuple(PEACHCARE_BIRTHS),
} != pay.BIRTH_PAYERS_RECORDED_IN:
    raise ValueError("decision 8's years differ from _payer.BIRTH_PAYERS_RECORDED_IN")


def payers_recorded(year: int) -> set[str]:
    """The payers with births in ``year`` (decisions 7 and 8)."""
    if year <= MEDICAID_ONLY[1]:
        return {"medicaid", "unknown"}
    if year <= NOT_RECORDED[1]:
        return {"unknown"}
    return (
        set(CERTIFICATE_PAYERS)
        | ({"medicare"} if year in MEDICARE_BIRTHS else set())
        | ({"peachcare"} if year in PEACHCARE_BIRTHS else set())
    )


# Georgia's unknown-payer births the prose quotes: its fall from MIX_FROM
# (under 1% of Georgia's births from UNKNOWN_SMALL_FROM).
UNKNOWN_BIRTHS = {2008: 34_430, 2014: 2_340, 2015: 715}
UNKNOWN_SMALL_FROM = 2015
UNKNOWN_SMALL_MAX = 0.01
# Georgia's births: the first served year (description).
ALL_BIRTHS = {2008: 146_464}
STATE_NEWEST = {
    "all": 125_143,
    "medicaid": 49_852,
    "private_insurance": 57_371,
    "self_pay": 10_218,
    "other": 7_533,
    "unknown": 169,
}
# The statewide shift the prose quotes: Medicaid down, private up, 2023-2025.
SHIFT_FROM = 2023
SHIFT_BIRTHS = {"all": 125_005, "medicaid": 56_148, "private_insurance": 52_565}

# County-years where a payer's share sits far from the county's usual level
# (decision 9; kept as published, no mask). Screen: a payer's share more than
# SCREEN_POINTS from that county's own median share over SCREEN_FROM to the
# newest year, with at least SCREEN_MIN_BIRTHS births (SCREEN_MIN_UNKNOWN
# for unknown payer). The set is pinned (facts): a re-pull that changes it
# stops the run until the set and the prose are updated.
SCREEN_FROM = MIX_FROM
SCREEN_POINTS = 0.25
SCREEN_MIN_BIRTHS = 100
SCREEN_MIN_UNKNOWN = 25
CODING_BLOCKS: dict[int, tuple[str, ...]] = {
    2008: (
        "Baker",
        "Banks",
        "Barrow",
        "Calhoun",
        "Chattooga",
        "Cherokee",
        "Clay",
        "Clayton",
        "Coweta",
        "Dawson",
        "Dougherty",
        "Early",
        "Fayette",
        "Floyd",
        "Forsyth",
        "Fulton",
        "Gwinnett",
        "Habersham",
        "Hall",
        "Jackson",
        "Lee",
        "Lumpkin",
        "Mitchell",
        "Pickens",
        "Polk",
        "Quitman",
        "Rabun",
        "Randolph",
        "Sumter",
        "Terrell",
        "Towns",
        "White",
        "Worth",
    ),
    2009: (
        "Baker",
        "Barrow",
        "Calhoun",
        "Cherokee",
        "Clay",
        "Coweta",
        "Dade",
        "Dawson",
        "Dougherty",
        "Echols",
        "Fayette",
        "Forsyth",
        "Gwinnett",
        "Hall",
        "Jasper",
        "Lee",
        "Lumpkin",
        "Mitchell",
        "Polk",
        "Randolph",
        "Sumter",
        "Terrell",
        "Walker",
        "Washington",
        "White",
        "Worth",
    ),
    2010: (
        "Baker",
        "Calhoun",
        "Clay",
        "Coweta",
        "Dougherty",
        "Early",
        "Fayette",
        "Gwinnett",
        "Jasper",
        "Lee",
        "Mitchell",
        "Polk",
        "Quitman",
        "Randolph",
        "Sumter",
        "Terrell",
        "Walker",
        "Worth",
    ),
    2011: (
        "Baker",
        "Calhoun",
        "Catoosa",
        "Charlton",
        "Clay",
        "Dade",
        "Dougherty",
        "Habersham",
        "Jasper",
        "Lee",
        "Mitchell",
        "Rabun",
        "Randolph",
        "Stephens",
        "Sumter",
        "Terrell",
        "Walker",
        "Worth",
    ),
    2012: (
        "Baker",
        "Calhoun",
        "Clay",
        "Dougherty",
        "Habersham",
        "Lee",
        "Mitchell",
        "Rabun",
        "Randolph",
        "Stephens",
        "Sumter",
        "Terrell",
        "Washington",
        "Worth",
    ),
    2013: ("Lee", "Pickens", "Rabun", "Stephens", "Sumter"),
    2020: ("Early",),
    2021: ("Early",),
    2022: ("Early", "Gordon"),
    2023: ("Early", "Gordon", "Montgomery", "Toombs"),
    2024: ("Early", "Montgomery", "Seminole", "Toombs"),
    2025: ("Early", "Gordon", "Toombs"),
}
# The kinds of block (block_kinds), pinned: "unknown", a county-year whose
# unknown share is far above the county's usual level (payer not recorded),
# all in SCREEN_FROM..UNKNOWN_BLOCKS_TO; before LATE_BLOCKS_FROM, "other_up",
# a swap into all other payers, or one of MEDICAID_JUMPS; from
# LATE_BLOCKS_FROM, "late", all other payers below LATE_OTHER_MAX as Medicaid
# or private insurance rises, in LATE_RECODED.
UNKNOWN_BLOCKS_TO = 2012
LATE_BLOCKS_FROM = 2014
LATE_RECODED = ("Early", "Gordon", "Montgomery", "Seminole", "Toombs")
LATE_OTHER_MAX = 0.10
MEDICAID_JUMPS = {(2008, "Early")}
BLOCK_KIND_COUNTS = {"unknown": 94, "other_up": 19, "medicaid_up": 1, "late": 15}
# The examples the prose quotes: {year: (all births, the payer's births)}.
DOUGHERTY, TERRELL, SUMTER, TOOMBS = "13095", "13273", "13261", "13279"
EARLY, BAKER = "13099", "13007"
COUNTY_EXAMPLES = {
    (DOUGHERTY, "unknown"): {2008: (1_601, 1_567)},
    (TERRELL, "unknown"): {2010: (144, 144)},
    (BAKER, "unknown"): {2010: (34, 32)},
    (SUMTER, "other"): {2011: (414, 298)},
    (EARLY, "medicaid"): {2008: (175, 117)},
    (TOOMBS, "other"): {2023: (369, 11)},
}


def _county_pins() -> list[dict]:
    """Pins on the quoted county-years: the payer's births and all births
    (the denominator on its row)."""
    return [
        {"county_fips": fips, "year": y, "payer": payer, COUNT: count, TOTAL: total}
        for (fips, payer), series in COUNTY_EXAMPLES.items()
        for y, (total, count) in series.items()
    ]


def _state(year: int, payer: str, births: int) -> dict:
    """A Georgia pin: the payer's births, or all births ("all") on the
    medicaid row's denominator (decision 13)."""
    if payer == "all":
        return pay.state_pin(year, "medicaid", None, **{TOTAL: births})
    return pay.state_pin(year, payer, None, **{COUNT: births})


PINS = [
    *(_state(NEWEST_YEAR, p, n) for p, n in STATE_NEWEST.items()),
    *(_state(y, "all", n) for y, n in ALL_BIRTHS.items()),
    *(_state(y, "unknown", n) for y, n in UNKNOWN_BIRTHS.items()),
    *(_state(y, "medicare", n) for y, n in MEDICARE_BIRTHS.items()),
    *(_state(y, "peachcare", n) for y, n in PEACHCARE_BIRTHS.items()),
    *(_state(SHIFT_FROM, p, n) for p, n in SHIFT_BIRTHS.items()),
    *_county_pins(),
]

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def build_gold(manifest: TransformManifest, years: tuple[int, ...]) -> pl.DataFrame:
    """The page's payer list checked, then every year read, checked and
    finished one at a time (``_payer.build_gold``; ``check_none`` compares
    the All Payors rows with the ``none`` responses)."""
    manifest.add_note("page_payer_labels", pay.check_page_payers(PAYER_TOPIC))
    return pay.build_gold(PAYER_TOPIC, years, manifest)


def check_payer_rates(years: tuple[int, ...]) -> int:
    """Decision 6: every published payer birth rate equals the all row's rate
    x the payer's births / all births of the place, so it divides by the all
    row's females, not the payer's mothers. Stops otherwise; returns the
    rates checked. Reads each year's payer response a second time, with the
    rate: ``_payer.read_year`` keeps only the count measure and cannot be
    edited here (26 small responses, about a second)."""
    rules = rt.page_rules(BRONZE_DIR, bh.MODULE)
    measures = {bh.BIRTHS_MEASURE: "b", RATE_MEASURE: "r"}
    checked = 0
    for year in years:
        (path,) = rt.response_files(BRONZE_DIR, bh.MODULE, year, "payer", None)
        frame, _ = rt.decode_file(path, rules, measures, year=year)
        body = frame.filter(~pl.col("is_summary"))
        totals = body.filter(pl.col(pay.PAYER_DIM) == pay.PAYER_TOTAL_LABEL).select(
            rt.GEO, pl.col("b").alias("b_all"), pl.col("r").alias("r_all")
        )
        rows = body.filter(
            (pl.col(pay.PAYER_DIM) != pay.PAYER_TOTAL_LABEL) & pl.col("r").is_not_null()
        ).join(totals, on=rt.GEO, how="left", validate="m:1")
        rows = rows.filter((pl.col("b_all") > 0) & pl.col("r_all").is_not_null())
        bad = rows.filter(
            (pl.col("r") - pl.col("r_all") * pl.col("b") / pl.col("b_all")).abs()
            > 1e-9 * pl.max_horizontal(1.0, pl.col("r_all"))
        )
        if bad.height:
            raise ValueError(
                f"{path.name}: a payer birth rate does not divide by the all row's "
                f"females on {bad.height} rows: {bad.head(5)}; revisit decision 6"
            )
        checked += rows.height
    return checked


def check_dropped_years(manifest: TransformManifest) -> dict:
    """Decision 7: the years before MIX_FROM, not served. Decodes each one's
    payer response and checks it as the served years' are (request, counts,
    summary rows and the payer partition), then stops unless its recording
    era holds: the payers with births in Georgia are exactly
    :func:`payers_recorded`, no place has births of any other payer, the
    transition year's births are mostly unknown payer, and Georgia's pinned
    births match. Every decoded row is recorded as filtered with
    DROPPED_REASON. Returns the figures the prose quotes."""
    rules = rt.page_rules(BRONZE_DIR, bh.MODULE)
    checks: dict[str, int] = {}
    pins = {
        "all": DROPPED_ALL_BIRTHS,
        "medicaid": DROPPED_MEDICAID_BIRTHS,
        "unknown": DROPPED_UNKNOWN_BIRTHS,
    }
    medicaid_shares: dict[int, float] = {}
    transition: dict[str, float] = {}
    for year in DROPPED_YEARS:
        (path,) = rt.response_files(
            BRONZE_DIR, bh.MODULE, year, pay.PAYER_BREAKDOWN, None
        )
        frame, request = rt.decode_file(path, rules, MEASURE.columns, year=year)
        pay.check_request(request, PAYER_TOPIC, path.name)
        pay.check_counts(frame, COUNT, path.name)
        pay.check_summary_rows(frame, PAYER_TOPIC, path.name, checks)
        body = frame.filter(~pl.col("is_summary")).with_columns(
            pl.col(pay.PAYER_DIM).replace_strict(pay.PAYER_CODES).alias("payer")
        )
        with_births = body.filter((pl.col("payer") != "all") & (pl.col(COUNT) > 0))
        state = body.filter(pl.col(rt.GEO) == rt.STATE)
        births = dict(state.select("payer", COUNT).iter_rows())
        state_payers = set(with_births.filter(pl.col(rt.GEO) == rt.STATE)["payer"])
        any_payers = set(with_births["payer"])
        wrong_pins = {
            p: (births[p], pinned[year])
            for p, pinned in pins.items()
            if year in pinned and births[p] != pinned[year]
        }
        if (
            state_payers != payers_recorded(year)
            or not any_payers <= payers_recorded(year)
            or wrong_pins
        ):
            raise ValueError(
                f"{year}: payers with births {sorted(state_payers)} (any place: "
                f"{sorted(any_payers)}), pins {wrong_pins}: the recording eras "
                "moved; revisit the 2008 start (decision 7)"
            )
        if year <= MEDICAID_ONLY[1]:
            medicaid_shares[year] = births["medicaid"] / births["all"]
        if year == TRANSITION_YEAR:
            share = births["unknown"] / births["all"]
            counties = body.filter(
                (pl.col(rt.GEO) != rt.STATE) & (pl.col("payer") == "unknown")
            ).join(
                body.filter(pl.col("payer") == "all").select(
                    rt.GEO, pl.col(COUNT).alias("_all")
                ),
                on=rt.GEO,
            )
            if share < TRANSITION_UNKNOWN_MIN:
                raise ValueError(f"{year}: unknown payer is {share:.1%} of births")
            transition = {
                "unknown_share": share,
                "unknown_county_median": float(
                    (counties[COUNT] / counties["_all"]).median()
                ),
            }
        manifest.record_bronze(year, frame.height)
        manifest.record_file(
            Path(f"{year}/{path.name}"),
            year,
            pay.PAYER_BREAKDOWN,
            frame.height,
            list(MEASURE.columns),
        )
        manifest.record_filtered(year, frame.height, DROPPED_REASON)
    manifest.add_note("dropped_years_summary_row_checks", checks)
    return {
        "medicaid_share_medicaid_only_era_min": min(medicaid_shares.values()),
        "medicaid_share_medicaid_only_era_max": max(medicaid_shares.values()),
        "transition_unknown_share": transition["unknown_share"],
        "transition_unknown_county_median": transition["unknown_county_median"],
    }


def remove_stale_partitions(manifest: TransformManifest) -> list[int]:
    """Delete this topic's own ``year=YYYY`` partitions for years it no
    longer serves (``export_to_parquet`` writes only the years it gets, so a
    narrowed span would leave the old files beside the new gold). Only
    Parquet files inside ``GOLD_DIR/year=YYYY`` for a year outside
    EXPECTED_YEARS are removed; anything else there stops the run."""
    removed = []
    for part in sorted(GOLD_DIR.glob("year=*")):
        year = int(part.name.removeprefix("year="))
        if not part.is_dir() or year in EXPECTED_YEARS:
            continue
        files = list(part.iterdir())
        if any(f.suffix != ".parquet" or not f.is_file() for f in files):
            raise ValueError(f"{part}: unexpected contents {files}; not removed")
        for f in files:
            f.unlink()
        part.rmdir()
        removed.append(year)
    if removed:
        manifest.add_note("stale_partitions_removed", removed)
    return removed


def check_all_rows_match_births(gold: pl.DataFrame) -> int:
    """Decision 5: ``num_births_all_payers`` equals the births gold's totals
    (``demographic = 'all'``, ``mother_age = 'all'``) for every place and
    served year (the births gold also holds the years before MIX_FROM). Stops
    on a missing births gold, a missing place-year on either side or any
    different count; returns the place-years compared."""
    files = sorted(BIRTHS_GOLD_DIR.glob("year=*/*.parquet"))
    if not files:
        raise FileNotFoundError(
            f"No {BIRTHS_TOPIC} gold in {BIRTHS_GOLD_DIR}: run "
            "src.etl.health.oasis.births.transform first (decision 5)."
        )
    births = (
        pl.scan_parquet(files, hive_partitioning=False)
        .filter(
            (pl.col("demographic") == "all")
            & (pl.col(bh.MOTHER_AGE_COL) == "all")
            & pl.col("year").is_in(EXPECTED_YEARS)
        )
        .select("year", "county_fips", pl.col(bh.BIRTHS_COL).alias("_births"))
        .collect()
    )
    ours = gold.select("year", "county_fips", pl.col(TOTAL).alias(COUNT)).unique()
    if ours.select("year", "county_fips").is_duplicated().any():
        raise ValueError(f"{TOTAL} differs between payer rows of a place-year")
    joined = ours.join(
        births,
        on=["year", "county_fips"],
        how="full",
        nulls_equal=True,
        coalesce=True,
    )
    bad = joined.filter(
        pl.col(COUNT).is_null()
        | pl.col("_births").is_null()
        | (pl.col(COUNT) != pl.col("_births"))
    )
    if bad.height or joined.height != len(EXPECTED_YEARS) * NUM_PLACES:
        raise ValueError(
            f"{TOTAL} differs from the {BIRTHS_TOPIC} gold on {bad.height} "
            f"of {joined.height} place-years: {bad.head(5)}"
        )
    return joined.height


# =============================================================================
# 5. Facts quoted in the prose
# =============================================================================


def check_payer_eras(gold: pl.DataFrame) -> dict[str, list[str]]:
    """Decisions 7 and 8: per year, the payers with births in Georgia are
    exactly :func:`payers_recorded` (counties add up to Georgia and counts
    are >= 0, contract checks, so a payer with none in Georgia has none in
    any place). Returns them for the manifest."""
    found = (
        gold.filter(
            pl.col("county_fips").is_null()
            & (pl.col(pay.PAYER_COL) != "all")
            & (pl.col(COUNT) > 0)
        )
        .group_by("year")
        .agg(pl.col(pay.PAYER_COL).sort())
    )
    eras = {int(y): list(p) for y, p in found.iter_rows()}
    wrong = {
        y: eras.get(y, [])
        for y in EXPECTED_YEARS
        if set(eras.get(y, [])) != payers_recorded(y)
    }
    if wrong:
        raise ValueError(
            f"payers recorded per year moved: {wrong}; update the eras, pins, "
            "quality checks and prose (decisions 7 and 8)"
        )
    return {str(y): p for y, p in sorted(eras.items())}


def blocks_by_county() -> dict[str, list[tuple[int, int]]]:
    """``CODING_BLOCKS`` by county: each county's runs of flagged years."""
    return pay.blocks_by_county(CODING_BLOCKS)


def block_kinds(flagged: pl.DataFrame, rows: pl.DataFrame) -> dict[str, list]:
    """Each flagged county-year's kind (decision 9; the prose names each):
    ``unknown`` where unknown payer is flagged above the county's median;
    else, before LATE_BLOCKS_FROM, ``other_up`` where all other payers are
    flagged above it, or ``medicaid_up`` where only Medicaid is (pinned in
    MEDICAID_JUMPS); from LATE_BLOCKS_FROM, ``late``, where all other payers
    are below LATE_OTHER_MAX. Stops on a county-year that fits none."""
    up = flagged.with_columns(up=pl.col(KEY_METRIC) > pl.col("med"))
    kinds: dict[str, list] = {k: [] for k in BLOCK_KIND_COUNTS}
    for (year, fips, name), sub in up.group_by(
        ["year", "county_fips", "name"], maintain_order=True
    ):
        moves = dict(sub.select(pay.PAYER_COL, "up").iter_rows())
        # Every payer's share and county median in this county-year.
        here = {
            p: (s, m)
            for p, s, m in rows.filter(
                (pl.col("year") == year) & (pl.col("county_fips") == fips)
            )
            .select(pay.PAYER_COL, KEY_METRIC, "med")
            .iter_rows()
        }
        other = here["other"][0]
        rises = any(here[p][0] > here[p][1] for p in ("medicaid", "private_insurance"))
        if moves.get("unknown") is True and year <= UNKNOWN_BLOCKS_TO:
            kind = "unknown"
        elif year < LATE_BLOCKS_FROM and moves.get("other") is True:
            kind = "other_up"
        elif year < LATE_BLOCKS_FROM and moves == {"medicaid": True}:
            kind = "medicaid_up"
        elif (
            year >= LATE_BLOCKS_FROM
            and name in LATE_RECODED
            and other < LATE_OTHER_MAX
            and rises
        ):
            kind = "late"
        else:
            raise ValueError(
                f"coding block {name} {year} fits no kind the prose names: {moves}"
            )
        kinds[kind].append((int(year), name, other))
    counts = {k: len(v) for k, v in kinds.items()}
    jumps = {(y, n) for y, n, _ in kinds["medicaid_up"]}
    late_names = {n for _, n, _ in kinds["late"]}
    if (
        counts != BLOCK_KIND_COUNTS
        or jumps != MEDICAID_JUMPS
        or late_names != set(LATE_RECODED)
    ):
        raise ValueError(
            f"coding-block kinds moved: {counts}, Medicaid jumps {jumps}, late "
            f"counties {sorted(late_names)}; update the pins and the prose"
        )
    return kinds


def coding_blocks(gold: pl.DataFrame, names: dict[str, str]) -> dict:
    """The county-years the screen flags, checked against ``CODING_BLOCKS``
    (decision 9), their kinds (:func:`block_kinds`) and the figures the prose
    quotes about them. The screen is ``_payer``'s, with this topic's floors."""
    rows = pay.screen_rows(gold, PAYER_TOPIC, from_year=SCREEN_FROM).with_columns(
        name=pl.col("county_fips").replace_strict(names)
    )
    flagged = pay.flag_coding_blocks(
        rows,
        PAYER_TOPIC,
        points=SCREEN_POINTS,
        min_events=SCREEN_MIN_BIRTHS,
        min_events_by_payer={"unknown": SCREEN_MIN_UNKNOWN},
    )
    pay.check_coding_blocks(pay.blocks_by_year(flagged, names), CODING_BLOCKS)
    kinds = block_kinds(flagged, rows)
    unknown_small = sorted(
        {
            name
            for name, total in flagged.filter(
                (pl.col(pay.PAYER_COL) == "unknown")
                & (pl.col(TOTAL) < SCREEN_MIN_BIRTHS)
            )
            .select("name", TOTAL)
            .iter_rows()
        }
    )
    toombs_med = rows.filter(
        (pl.col("county_fips") == TOOMBS) & (pl.col(pay.PAYER_COL) == "other")
    )["med"][0]
    early_med = rows.filter(
        (pl.col("county_fips") == EARLY) & (pl.col(pay.PAYER_COL) == "medicaid")
    )["med"][0]
    return {
        "county_payer_years": flagged.height,
        "county_years": sum(len(c) for c in CODING_BLOCKS.values()),
        "counties": len(blocks_by_county()),
        "kind_counts": {k: len(v) for k, v in kinds.items()},
        "kind_years": {
            k: [min(y for y, _, _ in v), max(y for y, _, _ in v)]
            for k, v in kinds.items()
        },
        "unknown_small_counties": unknown_small,
        "late_other_max": round(max(o for _, _, o in kinds["late"]), 6),
        "toombs_other_median": round(float(toombs_med), 6),
        "early_medicaid_median": round(float(early_med), 6),
    }


def _share(state: pl.DataFrame, payer: str, year: int) -> float:
    """Georgia's share of births for one payer and year."""
    return float(
        state.filter((pl.col(pay.PAYER_COL) == payer) & (pl.col("year") == year))[
            KEY_METRIC
        ].item()
    )


def _unknown_facts(gold: pl.DataFrame, names: dict[str, str]) -> dict:
    """Unknown payer's share: Georgia by year and the largest county share
    from UNKNOWN_SMALL_FROM."""
    unknown = gold.filter(pl.col(pay.PAYER_COL) == "unknown")
    state = unknown.filter(pl.col("county_fips").is_null()).sort("year")
    by_year = dict(state.select("year", KEY_METRIC).iter_rows())
    small = {y: s for y, s in by_year.items() if y >= UNKNOWN_SMALL_FROM}
    if (
        max(small.values()) >= UNKNOWN_SMALL_MAX
        or by_year[UNKNOWN_SMALL_FROM - 1] < UNKNOWN_SMALL_MAX
    ):
        raise ValueError(f"Georgia's unknown share moved: {by_year}")
    after = [s for y, s in by_year.items() if y > UNKNOWN_SMALL_FROM]
    counties = unknown.filter(pl.col("county_fips").is_not_null())
    top = (
        counties.filter(pl.col("year") >= UNKNOWN_SMALL_FROM)
        .sort([KEY_METRIC, "county_fips"], descending=[True, False])
        .row(0, named=True)
    )
    return {
        "unknown_share_by_year": {str(y): round(s, 5) for y, s in by_year.items()},
        "unknown_share": {y: by_year[y] for y in (MIX_FROM, 2014)},
        "unknown_share_after_min": min(after),
        "unknown_share_after_max": max(after),
        "top_county_unknown_recent": {
            "county": names[top["county_fips"]],
            **{k: top[k] for k in ("year", KEY_METRIC, COUNT, TOTAL)},
        },
    }


def _county_ranges(gold: pl.DataFrame, names: dict[str, str]) -> dict:
    """County ranges of the Medicaid and private insurance shares in the
    newest year, leaving out that year's coding-block counties (decision 9)."""
    blocked = [k for k, v in names.items() if v in CODING_BLOCKS[NEWEST_YEAR]]
    ranges = {}
    for payer in ("medicaid", "private_insurance"):
        sub = gold.filter(
            pl.col("county_fips").is_not_null()
            & (pl.col(pay.PAYER_COL) == payer)
            & (pl.col("year") == NEWEST_YEAR)
            & ~pl.col("county_fips").is_in(blocked)
        ).sort(KEY_METRIC, "county_fips")
        lo, hi = sub.row(0, named=True), sub.row(-1, named=True)
        ranges[payer] = {
            "min": round(lo[KEY_METRIC], 6),
            "min_county": names[lo["county_fips"]],
            "max": round(hi[KEY_METRIC], 6),
            "max_county": names[hi["county_fips"]],
        }
    return ranges


def facts(gold: pl.DataFrame, manifest: TransformManifest, dropped: dict) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest
    (``dropped``: :func:`check_dropped_years`'s figures for the years not
    served)."""
    pay.assert_pins(gold, PINS, KEY_METRIC)
    eras = check_payer_eras(gold)
    dim = load_counties_dimension()
    names = dict(zip(dim["county_fips"], dim["county_name"], strict=True))
    state = gold.filter(pl.col("county_fips").is_null())
    zero = pay.zero_denominator_rows(gold, PAYER_TOPIC)
    # The null_meaning says no share is NULL: every place has births every
    # year. A re-pull with a place-year of no births must reword it.
    if zero != {"rows": 0, "groups": 0, "share_nulls": 0}:
        raise ValueError(f"zero-denominator rows appeared: {zero}; reword the prose")
    out = {
        "dropped_years": {k: round(v, 6) for k, v in dropped.items()},
        "payers_recorded_by_year": eras,
        "state_shares_newest": {
            p: round(s, 6)
            for p, s in pay.state_shares(gold, PAYER_TOPIC, NEWEST_YEAR).items()
        },
        "shift_shares": {
            p: {y: round(_share(state, p, y), 6) for y in (SHIFT_FROM, NEWEST_YEAR)}
            for p in ("medicaid", "private_insurance")
        },
        **_unknown_facts(gold, names),
        "county_share_ranges_newest": _county_ranges(gold, names),
        "zero_denominator": zero,
        "coding_blocks": coding_blocks(gold, names),
    }
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 6. Contract prose
# =============================================================================

TITLE = "Births by Payer (OASIS)"
SUMMARY = (
    "Each payer's share of live births to Georgia-resident mothers (Medicaid, "
    "private, self-pay, other, unknown; Medicare, PeachCare), Georgia and its "
    f"counties, {YEARS_TEXT} (DPH OASIS)."
)
NCHS_URL = "https://www.cdc.gov/nchs/products/databriefs/db468.htm"
KNOWN_ISSUES_URL = (
    "https://oasis.state.ga.us/animatedchartingtool/help/knowndataissues/birth"
)
CODING_CLAUSE = "Some county-years reflect payer coding."
ERA_CLAUSE = f"Starts in {MIX_FROM}: payer was recorded only in part before."
BIRTHS_CLAUSE = (
    f"For rates, race, mother's age or births before {MIX_FROM} use the "
    f"{BIRTHS_TOPIC} topic; never add the two."
)
# Decision 12: _payer.CODING_CAUTION, births-worded (no hospital, no Medicare
# Advantage).
CODING_CAUTION = (
    "The payer is as recorded on each birth certificate, so recording changes "
    "show as jumps between payers. OASIS counts HMO and other managed care under "
    "private insurance and does not say where Medicaid managed-care plans fall "
    "(our caution)."
)
# Decision 6, births-worded (_payer.RATES_NOT_SERVED_SENTENCE says
# population and enrollees).
RATES_NOT_SERVED_SENTENCE = (
    "OASIS's payer birth 'rates' are not served: each divides a payer's births "
    "by the same females as the all row (the place's females 10-55; checked on "
    "every published rate), not by that payer's mothers."
)


def _pct(x: float) -> str:
    return f"{x:.1%}"


def _names(names: list[str] | tuple[str, ...]) -> str:
    """'A', 'A and B', 'A, B and C'."""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def limitations_lead() -> str:
    """The opening Data Talk reads (``_payer.limitations_lead``, births-worded,
    with the era and coding clauses; checked by :func:`check_limitations_cut`)."""
    return (
        "Our calculation from OASIS's counts: each payer's share of births to "
        "Georgia-resident mothers, by the birth certificate's payer (the "
        "delivery's, our reading). Births, not mothers. Unknown payer is in the "
        "denominator: the payers' shares add to 1. "
        f"{ERA_CLAUSE} {CODING_CLAUSE} {BIRTHS_CLAUSE}"
    )


def description_text(f: dict) -> str:
    s, r = f["state_shares_newest"], f["county_share_ranges_newest"]
    md, pv = r["medicaid"], r["private_insurance"]
    return (
        "Payer mix of live births to Georgia-resident mothers: each payer's share "
        "of the births, by the payer recorded on the birth certificate (Medicaid, "
        "Medicare, private insurance, self-pay, PeachCare, all other payers, "
        f"unknown), Georgia and each of its 159 counties, {YEARS_TEXT}, from "
        "Georgia DPH's OASIS: the payer's share (key metric, our calculation), "
        "the payer's births and all births of the place and year. It starts in "
        f"{MIX_FROM}: before then payer was recorded only as Medicaid or unknown "
        f"({MEDICAID_ONLY[0]}-{MEDICAID_ONLY[1]}), not at all "
        f"({NOT_RECORDED[0]}-{NOT_RECORDED[1]}) or partly ({TRANSITION_YEAR}), so "
        f"those years are not served; the {BIRTHS_TOPIC} topic has the births of "
        f"every year {bh.YEARS_TEXT}. Georgia {NEWEST_YEAR}: private insurance "
        f"{_pct(s['private_insurance'])}, Medicaid {_pct(s['medicaid'])}, self-pay "
        f"{_pct(s['self_pay'])}, all other payers {_pct(s['other'])}; by county "
        f"Medicaid runs from {_pct(md['min'])} ({md['min_county']}) to "
        f"{_pct(md['max'])} ({md['max_county']}) and private insurance from "
        f"{_pct(pv['min'])} ({pv['min_county']}) to {_pct(pv['max'])} "
        f"({pv['max_county']}), leaving out {_names(CODING_BLOCKS[NEWEST_YEAR])}, "
        f"whose {NEWEST_YEAR} shares reflect payer coding (limitations). Use it "
        "for who pays for births. For birth counts and rates, race and the "
        f"mother's age use the {BIRTHS_TOPIC} topic, whose {COUNT} are this "
        f"topic's {TOTAL}: never add across the two."
    )


def _births_by_year(births: dict[int, int]) -> str:
    """{2013: 13, 2014: 4} -> '2013 (13) and 2014 (4)'."""
    return _names([f"{y} ({n})" for y, n in births.items()])


def payer_meaning_sentence() -> str:
    """Decision 8: what the payer is, OASIS's definition and NCHS's item."""
    return (
        "OASIS defines the payer as 'the primary entity responsible for payment of "
        "services' and does not name the certificate item. The 2003 U.S. standard "
        "birth certificate records the principal source of payment for the "
        "delivery in four checkboxes (private insurance, Medicaid, self-pay, "
        f"other; NCHS, {NCHS_URL}), so the payer here is probably the delivery's "
        "principal payer (our reading; Georgia's own form is not published). The "
        "standard form has no Medicare or PeachCare box: medicare has births only "
        f"in {_births_by_year(MEDICARE_BIRTHS)} and peachcare only in "
        f"{_births_by_year(PEACHCARE_BIRTHS)}, 0 in every place in every other "
        "year, so they have rows only in those years (no value can exist in the "
        "others); births they paid for are probably counted under other payers "
        "(our reading)."
    )


def eras_sentence(f: dict) -> str:
    """Decision 7, after the cut: why the years before MIX_FROM are not
    served (their recording eras, checked on bronze every run)."""
    d = f["dropped_years"]
    return (
        f"OASIS publishes payer counts from {DROPPED_YEARS[0]}, but they are not "
        f"payer mix before {MIX_FROM}, so those years are not served (checked on "
        f"every run): in {MEDICAID_ONLY[0]}-{MEDICAID_ONLY[1]} a birth's payer is "
        "either Medicaid "
        f"({_pct(d['medicaid_share_medicaid_only_era_min'])}-"
        f"{_pct(d['medicaid_share_medicaid_only_era_max'])} of Georgia's births a "
        "year) or unknown, every other payer 0 in every place; in "
        f"{NOT_RECORDED[0]}-{NOT_RECORDED[1]} every birth is unknown payer; in "
        f"{TRANSITION_YEAR} {_pct(d['transition_unknown_share'])} of Georgia's "
        "births are unknown payer (a county median of "
        f"{_pct(d['transition_unknown_county_median'])}), the year OASIS says "
        "Georgia introduced the 2003 revision of the birth certificate (mid-2007, "
        f"{KNOWN_ISSUES_URL}; the link to payer is our reading). The "
        f"{BIRTHS_TOPIC} topic has the births of every year {bh.YEARS_TEXT}."
    )


def unknown_sentence(f: dict) -> str:
    u, top = f["unknown_share"], f["top_county_unknown_recent"]
    return (
        f"Unknown payer is {_pct(u[MIX_FROM])} of Georgia's births in {MIX_FROM}, "
        f"{_pct(u[2014])} in 2014 and under {UNKNOWN_SMALL_MAX:.0%} from "
        f"{UNKNOWN_SMALL_FROM} ({f['unknown_share_after_min']:.2%}-"
        f"{f['unknown_share_after_max']:.2%} a year from {UNKNOWN_SMALL_FROM + 1}), "
        f"so from {MIX_FROM} to "
        "2014 every other payer's share rises partly because fewer births lack a "
        f"payer. From {UNKNOWN_SMALL_FROM} it is at most {_pct(top[KEY_METRIC])} of "
        f"a county's births ({top['county']} {top['year']})."
    )


def shift_sentence(f: dict) -> str:
    """The statewide shift of the newest years (pinned counts)."""
    q = f["shift_shares"]
    md, pv = q["medicaid"], q["private_insurance"]
    return (
        f"Statewide, Medicaid's share falls from {_pct(md[SHIFT_FROM])} in "
        f"{SHIFT_FROM} to {_pct(md[NEWEST_YEAR])} in {NEWEST_YEAR} "
        f"({SHIFT_BIRTHS['medicaid']:,} to {STATE_NEWEST['medicaid']:,} births) and "
        f"private insurance's rises from {_pct(pv[SHIFT_FROM])} to "
        f"{_pct(pv[NEWEST_YEAR])} ({SHIFT_BIRTHS['private_insurance']:,} to "
        f"{STATE_NEWEST['private_insurance']:,}), after Medicaid's pandemic "
        "continuous enrollment ended in 2023 (our reading)."
    )


def coding_blocks_sentence(b: dict) -> str:
    """Decision 9: the county-years whose shares reflect payer coding."""
    by_county = blocks_by_county()
    listed = "; ".join(
        f"{name} {', '.join(pay.run_text(r) for r in runs)}"
        for name, runs in by_county.items()
    )
    ex = {k: next(iter(v.items())) for k, v in COUNTY_EXAMPLES.items()}
    dy, (dt, dn) = ex[(DOUGHERTY, "unknown")]
    ty, (tt, _) = ex[(TERRELL, "unknown")]
    by, (bt, bn) = ex[(BAKER, "unknown")]
    sy, (st, sn) = ex[(SUMTER, "other")]
    ey, (et, en) = ex[(EARLY, "medicaid")]
    oy, (ot, on) = ex[(TOOMBS, "other")]
    n, yrs = b["kind_counts"], b["kind_years"]
    late_from = yrs["late"][0]
    return (
        f"In {b['county_years']} county-years ({b['counties']} counties) a payer's "
        "share sits far from the county's usual level, which probably reflects how "
        "the payer was recorded, not the county's payer mix (our reading; a "
        f"payer's share more than {SCREEN_POINTS * 100:.0f} points from the "
        f"county's own median over {SCREEN_FROM}-{NEWEST_YEAR}, in a county-year "
        f"with {SCREEN_MIN_BIRTHS} or more births, or {SCREEN_MIN_UNKNOWN} or more "
        "for unknown payer). In "
        f"{n['unknown']} of them, all in {yrs['unknown'][0]}-{yrs['unknown'][1]}, "
        "unknown payer is far above the county's usual level, up to every birth "
        f"(Terrell {ty}: all {tt}; Dougherty {dy}: {_pct(dn / dt)} of {dt:,}; in "
        f"small counties too, such as {_names(b['unknown_small_counties'])}; "
        f"Baker {by}: {bn} of {bt}), which lowers every other payer's share there. "
        f"{n['other_up']} more, in {yrs['other_up'][0]}-{yrs['other_up'][1]}, are "
        f"swaps into all other payers (Sumter {sy}: {_pct(sn / st)} of {st} births), "
        f"and Early {ey} is a Medicaid jump ({_pct(en / et)} of {et} births, "
        f"against a median of {_pct(b['early_medicaid_median'])}). From "
        f"{late_from}, in {n['late']} county-years, all other payers fall under "
        f"{LATE_OTHER_MAX:.0%} as Medicaid or private insurance rises "
        f"({_names(LATE_RECODED)}; Toombs {oy}: {_pct(on / ot)} of {ot} births, "
        f"against a median of {_pct(b['toombs_other_median'])}), where the earlier "
        "or the later years may be the accurate ones (our reading). Those flagged "
        f"in {NEWEST_YEAR} ({_names(CODING_BLOCKS[NEWEST_YEAR])}) may not have "
        f"ended. All of them: {listed}. Compare a county's shares across years "
        "with care."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut,
    checked by :func:`check_limitations_cut`)."""
    return (
        f"{limitations_lead()} {bh.SCOPE_SENTENCE} {payer_meaning_sentence()} "
        f"{eras_sentence(f)} {unknown_sentence(f)} "
        f"{coding_blocks_sentence(f['coding_blocks'])} {shift_sentence(f)} "
        f"{CODING_CAUTION} {TOTAL} equals the {BIRTHS_TOPIC} topic's totals "
        "(demographic = 'all', mother_age = 'all') for every place and year, "
        "checked on every run; there is no payer total row. A share would be NULL "
        "only where a place had no "
        f"births in a year; every place had births in every year {YEARS_TEXT}, so "
        f"none is NULL. {NEWEST_YEAR}, the newest year, was added to OASIS on "
        f"{bh.NEWEST_YEAR_ADDED}; OASIS marks no year provisional. Counties add up "
        f"to Georgia. {RATES_NOT_SERVED_SENTENCE} tract_geoid is always NULL."
    )


def check_limitations_cut(limitations: str) -> str:
    """Stop unless what Data Talk reads of ``limitations``
    (``_truncate_at_sentence`` at 500 characters, cut at the last full stop)
    says: our calculation, the certificate's payer, births not mothers,
    unknown payer in the denominator, the 2008 start, the coding-block clause,
    and where the rates and earlier births are (``src/etl/health/CLAUDE.md``)."""
    from src.datatalk.answerer import _truncate_at_sentence

    cut = _truncate_at_sentence(limitations, 500)
    needles = (
        "Our calculation",
        "birth certificate",
        "not mothers",
        "Unknown payer is in the denominator",
        ERA_CLAUSE,
        CODING_CLAUSE,
        BIRTHS_CLAUSE,
    )
    missing = [n for n in needles if n not in cut]
    if missing:
        raise ValueError(f"limitations: {missing} fall outside Data Talk's cut")
    return cut


def usage_text() -> str:
    return (
        f"Look up payer mix with {KEY_METRIC}: the payers for one place and "
        f"year, or one payer over time ({YEARS_TEXT}; payer was recorded only in "
        f"part before {MIX_FROM}). There is no payer total row: {TOTAL} is every "
        "birth. Combine places or years within one payer by adding counts: "
        f"SUM({COUNT}) / SUM({TOTAL}), never an average of shares. {COUNT} adds "
        f"up across the payers to {TOTAL}, which repeats on every payer row, so "
        "never sum it across payers. medicare and peachcare have rows only in "
        "the years they were recorded. These are births, not mothers "
        f"(twins are two births). The {BIRTHS_TOPIC} topic counts the same births (its "
        f"{COUNT} equals this topic's {TOTAL}), has the birth and "
        "fertility rates, race and the mother's age, and the births of every year "
        f"{bh.YEARS_TEXT}: never add figures across the two. Read directly with "
        "DuckDB over Parquet."
    )


def column_specs(f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level). The
    payer, share and count columns follow ``_payer``'s, worded here for
    births (decision 12: the helper's say "place, year and cause")."""
    s = f["state_shares_newest"]
    gloss = "; ".join(f"{code} ({pay.PAYER_GLOSS[code]})" for code in pay.PAYERS)
    payer = pay.payer_column("", bh.DEFINITIONS_URL)
    payer["description"] = (
        "The payer recorded on the birth certificate, probably the delivery's "
        "principal payer (our reading; limitations). OASIS: 'the primary entity "
        f"responsible for payment of services'. Values: {gloss}. The payers never "
        f"overlap and add up to every birth ({TOTAL}); there is no total row. "
        f"medicare has rows only in {_years(MEDICARE_BIRTHS)} and peachcare only "
        f"in {_years(PEACHCARE_BIRTHS)} (no box on the certificate; "
        "limitations). Definitions: "
        f"{bh.DEFINITIONS_URL}."
    )
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": NEWEST_YEAR,
            "description": (
                f"Calendar year of the birth, {YEARS_TEXT}. Earlier years are not "
                f"served: payer was recorded only in part before {MIX_FROM} "
                f"(limitations); the {BIRTHS_TOPIC} topic has the births of every "
                f"year {bh.YEARS_TEXT}."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit FIPS of the mother's county of residence (FK to the "
                "counties dimension); NULL on Georgia's statewide row."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": "Always NULL: state and county rows only.",
        },
        payer,
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "proportion",
            "key_metric": True,
            "label": "Share of Births",
            "short_description": "The payer's share of the births (our calculation)",
            "null_meaning": (
                "NULL only where the place had no births in the year (a share of "
                "nothing is undefined; our rule, the counts stay 0). Every place "
                f"had births in every year {YEARS_TEXT}, so no share is NULL."
            ),
            "description": (
                "The payer's share of all births of the place and year: "
                f"{COUNT} / {TOTAL}, our calculation from OASIS's counts. Unknown "
                "payer is in the denominator, so the payers' shares add up "
                "to 1. Combine places or years "
                "within one "
                f"payer as SUM({COUNT}) / SUM({TOTAL}), never an average of "
                f"shares. Georgia {NEWEST_YEAR}: private_insurance "
                f"{s['private_insurance']:.4f}, medicaid {s['medicaid']:.4f}, "
                f"self_pay {s['self_pay']:.4f}, other {s['other']:.4f}, unknown "
                f"{s['unknown']:.4f}."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "metric_component": "numerator",
            "nullable": False,
            "description": (
                "Live births to mothers resident in the place whose payer is this "
                "payer; twins are two births. OASIS publishes every count, however "
                f"small; never NULL. The payers add up to {TOTAL}. Georgia "
                f"{NEWEST_YEAR}, medicaid: {STATE_NEWEST['medicaid']:,}."
            ),
        },
        {
            "name": TOTAL,
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "nullable": False,
            "description": (
                "All births of the place and year, every payer and unknown payer "
                f"included (OASIS's All Payors; the payers' {COUNT} summed), "
                "repeated on each payer's row as the share's denominator; it "
                f"equals the {BIRTHS_TOPIC} topic's {bh.BIRTHS_COL}. Never sum it "
                f"across payers. Georgia {NEWEST_YEAR}: {STATE_NEWEST['all']:,}."
            ),
        },
    ]


# =============================================================================
# 7. Quality checks (§15b)
# =============================================================================


def _years(years) -> str:
    return ", ".join(str(y) for y in years)


def share_checks() -> list[dict]:
    """``_payer.share_quality_checks``, with its one cause phrase reworded
    (decision 12; the topic has no cause column, so the SQL is unchanged) and
    the year check's description saying why it starts in MIX_FROM."""
    checks = pay.share_quality_checks(PAYER_TOPIC, EVENT)
    for check in checks:
        check["description"] = check["description"].replace(
            "the place, year and cause", "the place and year"
        )
        if check["name"] == f"year_from_{MIX_FROM}":
            check["description"] = (
                f"The topic starts in {MIX_FROM}: payer was recorded only in part "
                "before (limitations)."
            )
    return checks


def quality_checks() -> list[dict]:
    return [
        *share_checks(),
        hosp.full_grid_check(
            ROWS_BY_YEAR,
            (
                f"Every year has {NUM_PLACES} places x the payers of the year "
                f"(the five the certificate has, plus medicare in "
                f"{_years(MEDICARE_BIRTHS)} and peachcare in "
                f"{_years(PEACHCARE_BIRTHS)})."
            ),
        ),
        {
            "name": "every_place_has_births_every_year",
            "description": (
                "Every place had births in every year, so no share is NULL (the "
                "share's null_meaning)."
            ),
            "dimension": "completeness",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {TOTAL} = 0",
            "mustBe": 0,
        },
        {
            "name": f"georgia_unknown_under_1pct_from_{UNKNOWN_SMALL_FROM}",
            "description": (
                f"Unknown payer is under {UNKNOWN_SMALL_MAX:.0%} of Georgia's "
                f"births from {UNKNOWN_SMALL_FROM} (limitations)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND "
                f"payer = 'unknown' AND year >= {UNKNOWN_SMALL_FROM} AND "
                f"{KEY_METRIC} >= {UNKNOWN_SMALL_MAX}"
            ),
            "mustBe": 0,
        },
    ]


# Authored (the derived ones pin nothing).
EXAMPLE_QUERIES = [
    {
        "description": "Payer mix of Georgia's births, latest year",
        "query": (
            f"SELECT payer, {KEY_METRIC}, {COUNT}, {TOTAL} FROM {TOPIC} WHERE "
            f"year = {NEWEST_YEAR} AND county_fips IS NULL "
            f"ORDER BY {KEY_METRIC} DESC"
        ),
    },
    {
        "description": "Medicaid's share of each county's births, latest year",
        "query": (
            f"SELECT county_fips, {KEY_METRIC}, {COUNT}, {TOTAL} FROM {TOPIC} WHERE "
            f"year = {NEWEST_YEAR} AND county_fips IS NOT NULL AND payer = "
            f"'medicaid' ORDER BY {KEY_METRIC} DESC"
        ),
    },
    {
        "description": "Georgia's payer mix over time",
        "query": (
            f"SELECT year, payer, {KEY_METRIC} FROM {TOPIC} WHERE county_fips IS "
            "NULL ORDER BY year, payer"
        ),
    },
]

# Decision 12: no contract text may name a cause or a hospital (the payer
# helper's cause-worded prose) or Medicare Advantage.
_FORBIDDEN = re.compile(r"\bcauses?\b|\bhospitals?\b|medicare advantage", re.I)


def non_additive() -> list[dict]:
    """``_payer.payer_non_additive``, births-worded (decision 12)."""
    return [
        {
            "column": pay.PAYER_COL,
            "reason": (
                f"{TOTAL} is all births of the place and year, repeated on every "
                "payer's row, so summed across payers it counts the same births "
                f"once per payer. {COUNT} adds up across the payers to {TOTAL}."
            ),
            "metrics": [TOTAL],
        }
    ]


def check_births_wording(texts: list[str]) -> None:
    """Stop if any contract text names a cause, a hospital or Medicare
    Advantage (decision 12)."""
    hits = sorted({m.group(0) for t in texts for m in _FORBIDDEN.finditer(t)})
    if hits:
        raise ValueError(f"contract text is not births-worded: {hits}")


def emit_contract(f: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    limitations = limitations_text(f)
    check_limitations_cut(limitations)
    description, usage = description_text(f), usage_text()
    columns, checks, additive = column_specs(f), quality_checks(), non_additive()
    partitions = [pay.payer_partition(PAYER_TOPIC, EVENT)]
    check_births_wording(
        [limitations, description, usage, SUMMARY, TITLE]
        + [
            str(c)
            for c in (*columns, *checks, *additive, *partitions, *EXAMPLE_QUERIES)
        ]
    )
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description,
        title=TITLE,
        summary=SUMMARY,
        columns=columns,
        source=f"{bh.SOURCE}, by payor (Georgia birth certificates)",
        source_url=bh.SOURCE_URL,
        update_frequency="annual",
        year_range=(FIRST_YEAR, NEWEST_YEAR),
        limitations=limitations,
        usage=usage,
        quality_checks=checks,
        example_queries=EXAMPLE_QUERIES,
        # Nothing is suppressed: OASIS publishes every birth count, and the
        # share is NULL only on a zero denominator (none occurs). The
        # unrecorded eras' zeros are published zeros, caveated in limitations
        # (decision 7): null_semantics has no "not recorded" form, and
        # zero_is_real_from_year would call them withheld small counts.
        suppressed_to_null=False,
        zero_is_real=True,
        non_additive=additive,
        partitions=partitions,
        search_aliases={
            "en": [
                "who pays for births",
                "medicaid births",
                "medicaid babies",
                "delivery payer",
                "birth insurance type",
                "self-pay births",
                "uninsured births",
                "private insurance births",
                "peachcare",
                "maternity coverage",
            ],
            "es": [
                "quién paga los partos",
                "partos con medicaid",
                "bebés de medicaid",
                "seguro de maternidad",
                "seguro privado",
                "pago particular",
                "peachcare",
                "nacimientos sin seguro",
                "asegurados y sin seguro",
                "tipo de seguro",
            ],
        },
    )


# =============================================================================
# 8. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # check_bronze_years reads only bronze_dir and first_year (a PayerTopic).
    years = rt.check_bronze_years(PAYER_TOPIC, EXPECTED_YEARS)
    dropped = check_dropped_years(manifest)
    combined = build_gold(manifest, years)
    manifest.add_note("payer_birth_rates_checked", check_payer_rates(years))
    manifest.add_note(
        "all_rows_equal_births_gold_place_years", check_all_rows_match_births(combined)
    )
    # No §4b mask: counts are whole and published, and the share is a
    # proportion of its own denominator by construction (checked).
    f = facts(combined, manifest, dropped)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "payer", COUNT, TOTAL])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    remove_stale_partitions(manifest)
    pay.export_by_year(combined, GOLD_DIR, PAYER_TOPIC, years)
    manifest.write(GOLD_DIR)

    emit_contract(f)

    rows = combined.height
    del combined
    gc.collect()
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {rows:,} rows")


if __name__ == "__main__":
    main()

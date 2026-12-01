"""Transform OASIS Births into breastfeeding.

Live births breastfed at hospital discharge, from the birth certificate, to
Georgia-resident mothers, by the mother's county of residence, Georgia and
its 159 counties, 2013-2025: OASIS's percent of the group's births of known
breastfeeding status that were breastfed (key metric), the births breastfed
and all births; overall, by the mother's race and ethnicity (platform race
groups), by the mother's age and by the payer for the delivery, never
crossed.

OASIS's definition (DefBirth.html, "Births Breastfed and Percent Births
Breastfed"): "The number of live births reported to be breastfed upon
discharge, per 100 total live births ... Records with unknown values for this
selected measure are excluded from the denominator."

Bronze: the shared directory ``data/bronze/health/oasis/dtt_birth`` (the
Births module's GetData responses; this topic reads the ``none``,
``race-eth``, ``mage``, ``payer`` and ``ses`` requests, one response each a
year), listed in this topic's own ``bronze:`` field in ``topic-status.yaml``
(the entry keeps the shared ``&id007`` anchor that ``maternal_tobacco_use``
and ``prenatal_care`` alias). No population is read. Reading, the summary
cross-checks, the one-way race and mother's-age rows, the race residual and
finishing are the births helper ``src/etl/health/oasis/_births.py``; the
payer rows, the percent proof, the no-births mask and the shared columns,
checks and prose are the births percent helper
``src/etl/health/oasis/_birth_pct.py`` (``birth_outcomes`` is its worked
example). Neither helper is edited here; where this topic needs other words
(the denominator, the payer eras of a topic that starts in 2013), the
transform overrides the helper's column text locally.

Measure-family verdict (§2a; the bronze report's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 5, "breastfeeding"): one measure, a
characteristic of a live birth recorded on the birth certificate; the count
and the percent are the same event. One key metric, no category column.

Key metric (§4c): ``pct_of_births`` (``proportion``), OASIS's percent
/ 100. Neither count is its ``metric_component`` (decision 3).

Decisions (the run report lists each as made here):

1. **Years 2013-2025 only.** OASIS codes every breastfeeding cell, count and
   percent, of every place, breakdown and summary row ``-4`` ("too many
   missing records (>20%) to report a valid figure", ``_dtt.NEG_CODES``) in
   2000-2012, and publishes every year from 2013 (checked every run:
   ``check_withheld_years``; those rows are recorded as filtered). The item
   ("Is the infant being breastfed at discharge?") is on the 2003 revised
   birth certificate, which Georgia adopted in mid-2007 (per OASIS, the
   payer's own break): before then it was not collected, and in 2007-2012
   OASIS judged it too incomplete (our reading; the bronze shows only the
   code). OASIS applies the 20% rule to the whole year, not to each place: in
   2013 and 2014 some counties' births are mostly of unknown status and are
   published (decision 4).
2. **Rows.** Georgia and its 159 counties x one-way breakdowns:
   ``demographic`` (``all``, seven race groups, ``race_unknown``),
   ``mother_age`` (nine groups) and ``payer`` (the payers served that year:
   medicare only in 2013-2014, peachcare in 2013, 2014 and 2016), each total
   once: 160 x 23-25 = 3,680-4,000 rows a year (48,640 in all). ``race_unknown`` is all
   minus the seven race
   groups for both counts, with no percent (``_birth_pct`` decision 5). Race
   groups are comparable across these years: no county-year from 2013 has
   more than 25% of its births in race_unknown (checked; the births topics'
   recording break ends by 2013).
3. **The denominator is births of known breastfeeding status, not births.**
   On every row of every breakdown (SES included) OASIS's implied denominator
   (count x 100 / percent) is the group's births minus a whole number of
   births, at least the count (``_birth_pct.prove_percent`` with every year
   listed in ``inexact_years``; a year with no such births stops the run).
   Georgia's births of unknown status are pinned (``GEORGIA_LEFT_OUT``):
   12,687 (9.9%) in 2013, 10,929 (8.4%) in 2014, 4,074 (3.1%) in 2015, then
   320-1,721 a year (at most 1.3%). The counts' ratio runs 0.21-7.72
   percentage points below OASIS's percent for Georgia and far more in some
   counties (Glynn 2013: 30 breastfed of 980 births, 47 of known status,
   63.8%). So **neither count is tagged a ``metric_component``**
   (``components=False``, as the helper's docstring advises for wide gaps):
   tagged, Data Talk would test and pool SUM(breastfed) / SUM(births), a
   different and lower figure. The births of known status are not published
   and are not derived here (a judgment item).
4. **Unknown status by county** (decision 1's year-level rule): 13 counties
   in 2013 and 7 in 2014 have more than 20% of births of unknown status
   (Glynn 95.2% in 2013), none from 2015 (at most 16.5%); pinned and
   caveated inside Data Talk's cut and masked (decision 4 of 2026-10-29,
   below: every row over 20% unknown, these county totals among them).
5. **A 0 percent can rest on no birth of known status.** OASIS shows 0 (its
   null) where a group has births but none breastfed, whether or not any of
   them had a known status. **Where OASIS's other rows prove it, the 0 is
   NULL** (our mask, §4b; data-review Fix 1 of Claude and Codex,
   ``_birth_pct.mask_no_known_status``): the total row's known-status births (count /
   percent) minus each other group of the breakdown's lower bound (count /
   percent where positive, else its count) is 0, so the 0% groups have none
   and 0 of 0 is undefined, as for the no-births rows (decision 9). 163 rows
   (payer 145, race 13, mother's age 5; Brantley's 24 births of unknown payer
   in 2013), pinned, recorded per year and checked in SQL
   (``_birth_pct.zero_bound_check``). Their counts are NULL too since the
   orchestrator's ruling of 2026-10-30 (round 2): every birth of such a row
   is of unknown status, over decision 4's 20%, so ``_birth_pct.
   mask_missing_share`` NULLs the count (and race_unknown's where a race
   group's is). Only published figures are used and no withheld
   percent is recomputed. The other zeros in a place-year with births of
   unknown status were kept and caveated; since the orchestrator's decision
   4 extension (2026-10-30, data-review-claude Fix 2) the same bound masks
   those it proves over 20% unknown (Glynn 2013's 171 births of unknown
   payer show 0%, and at most 5 of them had a known status: NULL now), and
   only the zeros no bound settles are kept and caveated (a judgment item).
6. **County recording jumps.** Some county series move by more than 15
   percentage points in a year with 300+ births (Fayette 90.0% in 2014 then
   61.3% in 2015 and 41-47% since 2018; Lowndes 67.8% in 2019 then 51.4% in
   2020; Clarke 84.4%, 56.8% and 76.4% in 2023-2025). Our reading: the
   delivering hospital's recording, not breastfeeding. Counted
   (``jump_facts``), pinned and caveated, not masked.
7. **Payer and SES percents are valid** (each group's own births of known
   status; decision 3's proof covers them). **Payer is a one-way
   categorical**, recorded on the revised certificate in every served year
   (medicare has births only in 2013-2014 and peachcare in 2013, 2014 and
   2016, ``_birth_pct.PAYER_ERAS``, checked on gold). SES rows stay in bronze
   (no SES demographic category yet).
8. **Withheld percents.** OASIS codes the percent ``-5`` exactly on 1-4
   births breastfed (NULL); no other code appears from 2013 and no count is
   ever coded. ``null`` is zero.
9. **No births, no percent** (our mask, §4b, the helper's decision 4): where
   a group had no births in the place OASIS shows a percent of 0; NULL,
   counted per year on the manifest.
10. **Pinned figures** (``PINS``, ``GEORGIA_LEFT_OUT``,
    ``COUNTIES_OVER_FIFTH``, the jump and zero pins): Georgia's 2025 percent
    (79.93%, 99,598 breastfed of 125,143 births) and Fulton's, among others.
    A re-pull that moves one stops the run.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read; each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is a whole number of
copies of rows x measures and every copy agrees with the first. Rows per
response are on the manifest (``files_processed``); every decoded row not
carried to gold is recorded as filtered with its reason.

Dedup tie-break: a documented no-op. Each (year, place, demographic,
mother_age, payer) is built once; ``sort_col`` = ``num_births`` would keep
the published births were a key ever repeated, and the collision guard runs
first (``_births.finish_year``).

**Shane's decisions of 2026-10-29** (the rule: drop a row where no value
can exist; keep it with NULLs where a value exists but is withheld), through
``_birth_pct``: payer rows only from 2008 (decision 5c, as ``births_by_payer``),
medicare rows only in 2013-2014 and peachcare only in 2013, 2014 and 2016
(decision 5a; their dropped rows have 0 births in every place, checked on
bronze); and OASIS's 20%-missing rule per row (decision 4,
``_birth_pct.mask_missing_share``): where more than 20% of a row's births have
an unknown value for the measure (births minus count / percent), its percent
and count are NULL, ``num_births`` kept, and ``race_unknown``'s count is NULL
where an input of it is. OASIS's figures (the pins) are checked before that
mask, the served figures after it.
Here it NULLs the 20 county totals above among its rows (most in
2013-2014); it runs after decision 5's 0-of-0 mask, whose bound needs every
count. Its extension (the orchestrator's ruling of 2026-10-30) masks the 0%
and withheld rows the bound proves over 20% unknown (data-review-claude Fix
2); the counts' NULLs are pinned to the masks' tallies (Fix 3). Decision 3's
race mask (the births topic's share, ``_birth_pct.mask_unknown_race``) is
applied too; no county-year from 2013 is over 20%, so it NULLs nothing here.
The prose's add-up sentences say where the masks break the sums, and its
quoted shares are the served gold's (Fix 1). Hall's 2013-2023 plateau and
Georgia's 2024 fall are caveated and checked (the review's carried
judgment).

**The round-2 reviews (2026-10-30)**, data-review-claude Fixes 1-3 and the
orchestrator's 0-of-0 ruling: the kept-0% count of ``limitations`` reads the
place-years with births of unknown status from the totals before the masks
(the masked county totals are exactly the place-years with the most), so it
counts 792 rows, not 764 (``unknown_place_years``); the add-up checks gain
their bounded form (``_birth_pct._partition_bounded``,
``_counties_bounded``); the grid check's row range is worded over the
served years (3,680-4,000); and the 0-of-0 rows' counts are NULL
(decision 5).

§4b masks: decisions 9 and 5 and the 20%-missing mask. Percents above 1 cannot occur
(count <= births
is checked); counts are whole and >= 0. Extreme-but-conceivable percents (a
county's 24% or 96%, a small group's 0% or 100%) are preserved as published.

Quality checks authored (§15b): the helper's (withheld on 1-4; no percent
without births; race_unknown without one; count <= births; one breakdown per
row; race groups, mother's ages and payers add to all and counties to
Georgia for both counts; payer eras, reworded for 2013-2025; the full grid;
tract_geoid NULL; year >= 2000), with three replaced or added here: the
row's own proof (count / percent a whole number of births between the count
and num_births) in place of the helper's widest-gap bound; "published
otherwise" (a published 0 included, since the 0-of-0 rows lose their count
too); decision 5's bound (no published 0% where the bound proves no birth of
known status); the bounded add-up checks (round 2); plus no year before
2013.

Usage:
    uv run python -m src.etl.health.oasis.breastfeeding.transform
"""

from __future__ import annotations

import gc
import logging
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _birth_pct as bp
from src.etl.health.oasis import _births as bh
from src.etl.health.oasis import _payer as pay
from src.etl.health.oasis import _rate_topic as rt
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "breastfeeding"
BRONZE_DIR = bh.BIRTH_DIR
GOLD_DIR = Path("data/gold/health/breastfeeding")

# Decision 1: bronze holds 2000-2025 (the births topics' pinned span); OASIS
# publishes breastfeeding only from FIRST_YEAR (every earlier cell is -4).
EXPECTED_YEARS = bh.EXPECTED_YEARS
FIRST_YEAR = 2013
SERVED_YEARS = tuple(y for y in EXPECTED_YEARS if y >= FIRST_YEAR)
WITHHELD_YEARS = tuple(y for y in EXPECTED_YEARS if y < FIRST_YEAR)
YEARS_TEXT = f"{SERVED_YEARS[0]}-{SERVED_YEARS[-1]}"
TOO_MANY_MISSING = -4  # _dtt.NEG_CODES: over 20% of records missing the item
MISSING_SHARE = 0.2  # OASIS's threshold behind -4
BREAKDOWNS = ("none", "race-eth", "mage", "payer", "ses")
WITHHELD_REASON = (
    "breastfeeding_withheld_by_oasis_2000_2012 (every breastfeeding count and "
    "percent coded -4: too many missing records (>20%); topic starts in "
    f"{FIRST_YEAR})"
)

COUNT_MEASURE = "Births Breastfed"
PCT_MEASURE = "Percent Births Breastfed"

# Decision 3: every served year leaves births of unknown status out of
# OASIS's denominator (proved per row by the helper, not assumed).
MEASURE = bp.PercentMeasure(
    "breastfed",
    COUNT_MEASURE,
    PCT_MEASURE,
    "breastfed at hospital discharge",
    inexact_years=SERVED_YEARS,
)
SETTING = bp.BirthPctTopic(
    measures=(MEASURE,),
    category_col=None,
    pct_col="pct_of_births",
    count_col="num_births_breastfed",
    payer=True,
    known_status="breastfeeding status",
    zero_of_zero=True,
)
KEY_METRIC = SETTING.pct_col
COUNT = SETTING.count_col
BIRTHS = bp.BIRTHS

# =============================================================================
# 2. Gold schema (from the setting)
# =============================================================================

NATURAL_KEYS = SETTING.natural_keys
METRIC_COLUMNS = SETTING.metric_columns
STANDARD_COLUMNS = SETTING.layout.standard_columns
TARGET_TYPES = SETTING.target_types

# =============================================================================
# 3. Pinned figures (a re-pull that moves one stops the run)
# =============================================================================

FULTON, GLYNN, FAYETTE, LOWNDES, CLARKE = "13121", "13127", "13113", "13185", "13059"
pin = bp.state_pin
cpin = bp.county_pin

# Probe figures: Georgia's 2025 percent and Fulton's.
GEORGIA_2025 = pin(2025, **{KEY_METRIC: 0.7993, COUNT: 99_598, BIRTHS: 125_143})
FULTON_2025 = cpin(FULTON, 2025, **{KEY_METRIC: 0.8314, COUNT: 9_073, BIRTHS: 10_932})
# The race, payer and mother's age gaps the description quotes (2025).
BLACK_2025 = pin(2025, demographic="black", **{KEY_METRIC: 0.7507, COUNT: 28_168})
WHITE_2025 = pin(2025, demographic="white", **{KEY_METRIC: 0.8178, COUNT: 43_912})
MEDICAID_2025 = pin(2025, payer="medicaid", **{KEY_METRIC: 0.7384, COUNT: 36_629})
PRIVATE_2025 = pin(
    2025, payer="private_insurance", **{KEY_METRIC: 0.8484, COUNT: 48_528}
)
TEEN_2025 = pin(2025, mother_age="15_17", **{KEY_METRIC: 0.6526, COUNT: 879})
GEORGIA_2013 = pin(2013, **{KEY_METRIC: 0.7825, COUNT: 90_629, BIRTHS: 128_511})
# Decision 4: the county with the most births of unknown status.
GLYNN_2013 = cpin(GLYNN, 2013, **{KEY_METRIC: 0.6383, COUNT: 30, BIRTHS: 980})
GLYNN_2013_KNOWN = 47
# Decision 5: a 0 percent on 171 births, at most 5 of them of known status.
GLYNN_ZERO = cpin(
    GLYNN, 2013, payer="unknown", **{KEY_METRIC: 0.0, COUNT: 0, BIRTHS: 171}
)
GLYNN_ZERO_KNOWN_AT_MOST = 5
# Decision 5 (data-review Fix 1): 0% groups provably with no birth of known
# status, NULL. Pinned: Brantley's 24 births of unknown payer in 2013 (its 93
# known-status births are all in medicaid 62, private 27 and the withheld
# self-pay and other, at least 2 each), and the count by breakdown.
BRANTLEY = "13025"
BRANTLEY_ZERO = cpin(
    BRANTLEY, 2013, payer="unknown", **{KEY_METRIC: None, COUNT: 0, BIRTHS: 24}
)
NO_KNOWN_MASKED = {"demographic": 13, "mother_age": 5, "payer": 145}
# Decision 6: county recording jumps (Georgia's percent, county percents).
FAYETTE_JUMP = {2014: 0.9, 2015: 0.6129}
LOWNDES_JUMP = {2019: 0.6777, 2020: 0.5141}
CLARKE_JUMP = {2023: 0.8444, 2024: 0.5681, 2025: 0.7642}
JUMPS = {FAYETTE: FAYETTE_JUMP, LOWNDES: LOWNDES_JUMP, CLARKE: CLARKE_JUMP}
JUMP_NAMES = {FAYETTE: "Fayette", LOWNDES: "Lowndes", CLARKE: "Clarke"}
# Hall's percent: at least HALL_PLATEAU in every year to HALL_LAST_HIGH, then
# below HALL_AFTER (checked in hall_facts; data-review-claude judgment).
HALL = "13139"
HALL_LAST_HIGH = 2023
HALL_PLATEAU = 0.98
HALL_AFTER = 0.85
# Georgia's fall in 2024 (checked in fall_facts): at least this many points.
FALL_YEAR = 2024
FALL_POINTS = 0.025
JUMP_POINTS = 0.15  # a year-to-year move the prose counts ...
JUMP_MIN_BIRTHS = 300  # ... in a county-year with this many births

PINS: list[dict] = [
    GEORGIA_2025,
    FULTON_2025,
    BLACK_2025,
    WHITE_2025,
    MEDICAID_2025,
    PRIVATE_2025,
    TEEN_2025,
    GEORGIA_2013,
    GLYNN_2013,
    GLYNN_ZERO,
    BRANTLEY_ZERO,
]
PINS += [
    cpin(fips, y, **{KEY_METRIC: v})
    for fips, series in JUMPS.items()
    for y, v in series.items()
]

# Decision 3: Georgia's births OASIS's denominator leaves out (its total row).
GEORGIA_LEFT_OUT: dict[int, int] = {
    2013: 12_687,
    2014: 10_929,
    2015: 4_074,
    2016: 1_721,
    2017: 1_162,
    2018: 794,
    2019: 1_165,
    2020: 320,
    2021: 328,
    2022: 390,
    2023: 470,
    2024: 592,
    2025: 540,
}
# Decision 4: counties with more than 20% of births of unknown status, by year
# (none in any other year).
COUNTIES_OVER_FIFTH = {2013: 13, 2014: 7}

# =============================================================================
# 4. Reading checks (decision 1)
# =============================================================================


def check_withheld_years(manifest: TransformManifest) -> dict[str, int]:
    """Decision 1: in every year before FIRST_YEAR, every breastfeeding cell
    (count and percent) of every row of every breakdown, summary rows
    included, is coded -4; stop otherwise. Each decoded row is recorded as
    filtered. Returns the rows checked per year (manifest)."""
    rules = rt.page_rules(BRONZE_DIR, bh.MODULE)
    measures = {COUNT_MEASURE: "_n", PCT_MEASURE: "_p"}
    checked: dict[str, int] = {}
    for year in WITHHELD_YEARS:
        rows = 0
        for breakdown in BREAKDOWNS:
            (path,) = rt.response_files(BRONZE_DIR, bh.MODULE, year, breakdown, None)
            frame, _ = rt.decode_file(path, rules, measures, year=year)
            published = frame.filter(
                pl.col("_n").is_not_null()
                | pl.col("_p").is_not_null()
                | (pl.col("_n__code") != TOO_MANY_MISSING).fill_null(True)
                | (pl.col("_p__code") != TOO_MANY_MISSING).fill_null(True)
            )
            if published.height:
                raise ValueError(
                    f"{year}/{path.name}: breastfeeding published or coded other "
                    f"than {TOO_MANY_MISSING} on {published.height} rows; revisit "
                    f"FIRST_YEAR ({FIRST_YEAR}) and the prose: {published.head(5)}"
                )
            manifest.record_file(
                Path(f"{year}/{path.name}"),
                year,
                breakdown,
                frame.height,
                list(measures),
            )
            rows += frame.height
        manifest.record_bronze(year, rows)
        manifest.record_filtered(year, rows, WITHHELD_REASON)
        logger.info(f"{year}: {rows:,} decoded rows filtered (breastfeeding all -4)")
        checked[str(year)] = rows
    return checked


# =============================================================================
# 5. Facts quoted in the prose
# =============================================================================


def unknown_facts(gold: pl.DataFrame, proof: bp.ProofTally) -> dict:
    """Decisions 3-4: Georgia's births of unknown status are GEORGIA_LEFT_OUT;
    the counties above OASIS's 20% are COUNTIES_OVER_FIFTH, Glynn 2013 the
    highest. Known-status births are count / percent (whole on every row:
    the helper's proof)."""
    seen = {int(y): n for y, n in proof.georgia_gap[MEASURE.value].items()}
    if seen != GEORGIA_LEFT_OUT:
        raise ValueError(
            f"Georgia's births of unknown status are {seen}, documented "
            f"{GEORGIA_LEFT_OUT}; update the prose."
        )
    totals = bp.totals(gold, SETTING)
    state = totals.filter(pl.col("county_fips").is_null()).sort("year")
    births = dict(state.select("year", BIRTHS).iter_rows())
    share = {y: n / births[y] for y, n in GEORGIA_LEFT_OUT.items()}
    points = dict(
        state.select(
            "year", (pl.col(KEY_METRIC) - pl.col(COUNT) / pl.col(BIRTHS)) * 100
        ).iter_rows()
    )
    counties = (
        totals.filter(pl.col("county_fips").is_not_null() & (pl.col(KEY_METRIC) > 0))
        .with_columns(
            _known=(pl.col(COUNT) / pl.col(KEY_METRIC)).round(0),
        )
        .with_columns(_unknown=1 - pl.col("_known") / pl.col(BIRTHS))
    )
    over = dict(
        counties.filter(pl.col("_unknown") > MISSING_SHARE)
        .group_by("year")
        .len()
        .iter_rows()
    )
    if over != COUNTIES_OVER_FIFTH:
        raise ValueError(
            f"counties above {MISSING_SHARE:.0%} unknown status: {over}, documented "
            f"{COUNTIES_OVER_FIFTH}; update the prose."
        )
    worst = counties.sort("_unknown", descending=True).row(0, named=True)
    if (worst["county_fips"], worst["year"], int(worst["_known"])) != (
        GLYNN,
        2013,
        GLYNN_2013_KNOWN,
    ):
        raise ValueError(f"the county with most unknown status moved: {worst}")
    later = counties.filter(pl.col("year") > max(COUNTIES_OVER_FIFTH))
    return {
        "georgia_unknown_births": {str(y): n for y, n in GEORGIA_LEFT_OUT.items()},
        "georgia_unknown_share": {str(y): round(v, 5) for y, v in share.items()},
        "georgia_points_below": {str(y): round(v, 4) for y, v in points.items()},
        "georgia_unknown_share_after": max(
            v for y, v in share.items() if y > max(COUNTIES_OVER_FIFTH) + 1
        ),
        "georgia_points_min": min(points.values()),
        "georgia_points_max": max(points.values()),
        "counties_over_fifth": {str(y): n for y, n in over.items()},
        "county_unknown_max": float(worst["_unknown"]),
        "county_unknown_max_later": float(later["_unknown"].max()),
    }


def _payer_known_at_most(gold: pl.DataFrame, fips: str, year: int) -> int:
    """Decision 5: the most births of known status the place-year's 0% payers
    can have together: the total's known births (count / percent) minus each
    published payer's and at least the count of each withheld payer (1-4
    breastfed, so at least that many known). Quoted as a bound only; nothing
    withheld is recomputed."""
    rows = gold.filter((pl.col("county_fips") == fips) & (pl.col("year") == year))
    total = bp.totals(rows, SETTING).row(0, named=True)
    payers = rows.filter(pl.col(bp.PAYER_COL) != "all")
    known = payers.filter(pl.col(KEY_METRIC) > 0).select(
        (pl.col(COUNT) / pl.col(KEY_METRIC)).round(0).sum()
    )
    withheld = payers.filter(pl.col(KEY_METRIC).is_null() & (pl.col(BIRTHS) > 0))
    return int(
        round(total[COUNT] / total[KEY_METRIC]) - known.item() - withheld[COUNT].sum()
    )


def zero_facts(gold: pl.DataFrame) -> dict:
    """Decision 5: rows with births and none breastfed (OASIS's 0 percent):
    NULL where provably no birth had a known status (the mask, pinned by
    breakdown), kept as 0 elsewhere; the kept 0s in a place-year with births of
    unknown status may still rest on few or none (counted)."""
    unknown = (
        bp.totals(gold, SETTING)
        .filter(
            (pl.col(KEY_METRIC) - pl.col(COUNT) / pl.col(BIRTHS)).abs()
            > 1e-9 * pl.max_horizontal(1.0, pl.col(KEY_METRIC))
        )
        .select("year", bp.place_key().alias("_place"))
    )
    zeros = gold.filter(
        (pl.col("demographic") != rt.RACE_UNKNOWN)
        & (pl.col(BIRTHS) > 0)
        & (pl.col(COUNT) == 0)
    )
    if zeros.filter(pl.col(KEY_METRIC) != 0).height:
        raise ValueError("a row with births and none breastfed is not 0% or NULL")
    masked = zeros.filter(pl.col(KEY_METRIC).is_null())
    by_breakdown = dict(
        sorted(
            masked.with_columns(_bd=bp.breakdown_expr(SETTING))
            .group_by("_bd")
            .len()
            .iter_rows()
        )
    )
    if by_breakdown != NO_KNOWN_MASKED:
        raise ValueError(
            f"0% groups with no known-status birth: {by_breakdown}, documented "
            f"{NO_KNOWN_MASKED}; update the prose."
        )
    zeros = zeros.filter(pl.col(KEY_METRIC).is_not_null())
    ambiguous = zeros.with_columns(_place=bp.place_key()).join(
        unknown, on=["year", "_place"], how="semi"
    )
    big = ambiguous.sort(BIRTHS, descending=True).row(0, named=True)
    if (big["county_fips"], big["year"], big[bp.PAYER_COL]) != (GLYNN, 2013, "unknown"):
        raise ValueError(f"the largest ambiguous 0% moved: {big}")
    bound = _payer_known_at_most(gold, GLYNN, 2013)
    if bound != GLYNN_ZERO_KNOWN_AT_MOST:
        raise ValueError(
            f"Glynn 2013's 0% payers have at most {bound} births of known status, "
            f"documented {GLYNN_ZERO_KNOWN_AT_MOST}; update the prose."
        )
    return {
        "zero_rows_with_births": zeros.height,
        "zero_rows_no_known_status_masked": masked.height,
        "zero_rows_place_has_unknowns": ambiguous.height,
        "zero_rows_place_has_unknowns_5_plus_births": ambiguous.filter(
            pl.col(BIRTHS) >= 5
        ).height,
    }


def jump_facts(gold: pl.DataFrame) -> dict:
    """Decision 6: county-years with JUMP_MIN_BIRTHS+ births whose percent
    moves more than JUMP_POINTS from the year before; each pinned county is
    among them."""
    counties = (
        bp.totals(gold, SETTING)
        .filter(pl.col("county_fips").is_not_null())
        .sort("county_fips", "year")
        .with_columns(_prev=pl.col(KEY_METRIC).shift(1).over("county_fips"))
    )
    jumps = counties.filter(
        (pl.col(BIRTHS) >= JUMP_MIN_BIRTHS)
        & ((pl.col(KEY_METRIC) - pl.col("_prev")).abs() > JUMP_POINTS)
    )
    seen = set(jumps["county_fips"])
    if not set(JUMPS) <= seen:
        raise ValueError(f"pinned recording jumps moved: {sorted(set(JUMPS) - seen)}")
    fayette = counties.filter(
        (pl.col("county_fips") == FAYETTE) & (pl.col("year") >= 2018)
    )[KEY_METRIC]
    return {
        "jump_county_years": jumps.height,
        "jump_counties": len(seen),
        "fayette_from_2018_min": float(fayette.min()),
        "fayette_from_2018_max": float(fayette.max()),
    }


def hall_facts(gold: pl.DataFrame) -> dict:
    """Hall's plateau (carried judgment of the 2026-10-29 and -30 reviews):
    at least HALL_PLATEAU every year to HALL_LAST_HIGH, then below
    HALL_AFTER; stop otherwise."""
    rows = bp.totals(gold, SETTING).filter(pl.col("county_fips") == HALL)
    series = dict(rows.select("year", KEY_METRIC).iter_rows())
    births = dict(rows.select("year", BIRTHS).iter_rows())
    high = [v for y, v in series.items() if y <= HALL_LAST_HIGH]
    after = {y: v for y, v in series.items() if y > HALL_LAST_HIGH}
    if min(high) < HALL_PLATEAU or max(after.values()) >= HALL_AFTER:
        raise ValueError(f"Hall's breastfeeding series moved: {series}")
    return {
        "hall_high_min": min(high),
        "hall_high_max": max(high),
        "hall_births_min": min(b for y, b in births.items() if y <= HALL_LAST_HIGH),
        "hall_births_max": max(b for y, b in births.items() if y <= HALL_LAST_HIGH),
        "hall_after": {str(y): v for y, v in sorted(after.items())},
    }


def fall_facts(gold: pl.DataFrame) -> dict:
    """Georgia's fall in FALL_YEAR (carried judgment): at least FALL_POINTS,
    and in how many counties with 1,000+ births the percent fell too."""
    totals = bp.totals(gold, SETTING)
    state = dict(
        totals.filter(pl.col("county_fips").is_null())
        .select("year", KEY_METRIC)
        .iter_rows()
    )
    before, after = state[FALL_YEAR - 1], state[FALL_YEAR]
    if before - after < FALL_POINTS:
        raise ValueError(f"Georgia's {FALL_YEAR} fall moved: {before} -> {after}")
    counties = (
        totals.filter(pl.col("county_fips").is_not_null())
        .sort("county_fips", "year")
        .with_columns(_prev=pl.col(KEY_METRIC).shift(1).over("county_fips"))
        .filter((pl.col("year") == FALL_YEAR) & (pl.col(BIRTHS) >= 1000))
    )
    return {
        "georgia_before_fall": before,
        "georgia_fall_year": after,
        "fall_counties_1000": counties.height,
        "fall_counties_1000_fell": counties.filter(
            pl.col(KEY_METRIC) < pl.col("_prev")
        ).height,
    }


def race_facts(gold: pl.DataFrame) -> dict:
    """Decision 2: race_unknown's share of births stays at most
    ``_births.UNKNOWN_SHARE_FLAG`` in every county-year (the race groups are
    comparable across the served years); Georgia's share by year."""
    rows = gold.filter(
        (pl.col(bh.MOTHER_AGE_COL) == "all") & (pl.col(bp.PAYER_COL) == "all")
    )
    wide = rows.pivot(
        on="demographic", index=["year", "county_fips"], values=BIRTHS
    ).with_columns(_share=pl.col(rt.RACE_UNKNOWN) / pl.col("all"))
    counties = wide.filter(pl.col("county_fips").is_not_null())
    if counties["_share"].max() > bh.UNKNOWN_SHARE_FLAG:
        raise ValueError(
            "a county-year has more than "
            f"{bh.UNKNOWN_SHARE_FLAG:.0%} of births in race_unknown: "
            f"{counties.sort('_share').tail(3)}; revisit decision 2"
        )
    state = wide.filter(pl.col("county_fips").is_null())
    return {
        "georgia_race_unknown_share_min": float(state["_share"].min()),
        "georgia_race_unknown_share_max": float(state["_share"].max()),
        "county_race_unknown_share_max": float(counties["_share"].max()),
    }


def facts(
    gold: pl.DataFrame, manifest: TransformManifest, proof: bp.ProofTally
) -> dict:
    """Data-derived figures of OASIS's published values (before our race and
    20%-missing masks: the pins, the unknown status, the zeros, the jumps),
    checked. The shares the prose quotes from rows a mask may NULL are taken
    again on the served gold (``masked_facts``; data-review-claude Fix 1)."""
    bp.assert_pins(gold, PINS, SETTING)
    eras = bp.check_payer_eras(gold, SETTING)
    manifest.add_note("payer_recording_eras", eras)
    # The no-births mask: the manifest's cells are exactly the gold rows with
    # no births that would otherwise carry OASIS's 0 (race_unknown has no
    # percent at all).
    masked = bp.no_births_masked(manifest, SETTING)
    gaps = bp.gap_facts(gold, SETTING)
    unmasked = gaps["no_births_rows"] - gaps["no_births_rows_by_slice"].get(
        rt.RACE_UNKNOWN, 0
    )
    if masked != unmasked:
        raise ValueError(f"no-births mask: manifest {masked}, gold {unmasked}")
    state = bp.totals(gold, SETTING).filter(pl.col("county_fips").is_null())
    series = {
        str(y): round(v, 4)
        for y, v in state.sort("year").select("year", KEY_METRIC).iter_rows()
    }
    return {
        **gaps,
        "no_births_masked": masked,
        **unknown_facts(gold, proof),
        **zero_facts(gold),
        **jump_facts(gold),
        **hall_facts(gold),
        **fall_facts(gold),
        **race_facts(gold),
        "georgia_series": series,
    }


def unknown_place_years(gold: pl.DataFrame) -> pl.DataFrame:
    """The place-years with births of unknown status (OASIS's total percent
    above count / births), read before the masks: decision 4 NULLs the county
    totals with the most (data-review-claude Fix 1, 2026-10-30 round 2)."""
    return (
        bp.totals(gold, SETTING)
        .filter(
            (pl.col(KEY_METRIC) - pl.col(COUNT) / pl.col(BIRTHS)).abs()
            > 1e-9 * pl.max_horizontal(1.0, pl.col(KEY_METRIC))
        )
        .select("year", bp.place_key().alias("_place"))
    )


def served_zero_facts(gold: pl.DataFrame, unknown: pl.DataFrame) -> dict:
    """The 0% rows with births left on the served gold in a place-year with
    births of unknown status (``unknown``: :func:`unknown_place_years`, before
    the masks; no bound settles these rows, the prose caveats them)."""
    zeros = (
        gold.filter((pl.col(KEY_METRIC) == 0) & (pl.col(BIRTHS) > 0))
        .with_columns(_place=bp.place_key())
        .join(unknown, on=["year", "_place"], how="semi")
    )
    return {
        "zero_rows_kept_place_has_unknowns": zeros.height,
        "zero_rows_kept_place_has_unknowns_5_plus_births": zeros.filter(
            pl.col(BIRTHS) >= 5
        ).height,
    }


def masked_facts(
    gold: pl.DataFrame,
    manifest: TransformManifest,
    pre: dict,
    missing: dict,
    race: dict,
    unknown: pl.DataFrame,
) -> dict:
    """The served (masked) gold's figures: decision 4's rows, which must
    include every county total above 20% unknown status (COUNTIES_OVER_FIFTH)
    and no pinned jump; the county range; the whole set on the manifest."""
    totals = bp.totals(gold, SETTING)
    counties = totals.filter(pl.col("county_fips").is_not_null())
    masked = dict(
        counties.filter(pl.col(KEY_METRIC).is_null() & (pl.col(COUNT).is_null()))
        .group_by("year")
        .len()
        .iter_rows()
    )
    if masked != COUNTIES_OVER_FIFTH:
        raise ValueError(
            f"county totals masked {masked}, documented {COUNTIES_OVER_FIFTH}"
        )
    jumps = counties.filter(
        pl.col("county_fips").is_in(list(JUMPS)) & pl.col(KEY_METRIC).is_null()
    ).join(
        pl.DataFrame(
            [(f, y) for f, ys in JUMPS.items() for y in ys],
            schema=["county_fips", "year"],
            orient="row",
        ).with_columns(pl.col("year").cast(pl.Int32)),
        on=["county_fips", "year"],
        how="semi",
    )
    if jumps.height:
        raise ValueError(f"a pinned recording jump is masked: {jumps}")
    big = counties.filter(
        (pl.col(BIRTHS) >= 1000) & (pl.col("year") == SERVED_YEARS[-1])
    ).sort(KEY_METRIC, descending=True)
    if big[KEY_METRIC].null_count():
        raise ValueError("a 1,000+ birth county of the newest year is masked")
    lowest = counties.filter(
        (pl.col(BIRTHS) >= 100) & pl.col(KEY_METRIC).is_not_null()
    ).sort(KEY_METRIC)
    glynn = gold.filter(
        (pl.col("county_fips") == GLYNN)
        & (pl.col("year") == 2013)
        & (pl.col(bp.PAYER_COL) == "unknown")
    )
    if glynn[KEY_METRIC].to_list() != [None] or glynn[COUNT].to_list() != [None]:
        raise ValueError(f"Glynn 2013's unknown payer is not masked: {glynn}")
    # The 0-of-0 rows: percent and count NULL (the orchestrator's ruling of
    # 2026-10-30), Brantley's pinned one among them.
    if missing["zero_of_zero_rows"] != sum(NO_KNOWN_MASKED.values()):
        raise ValueError(
            f"0-of-0 counts NULLed: {missing['zero_of_zero_rows']}, documented "
            f"{sum(NO_KNOWN_MASKED.values())}"
        )
    brantley = gold.filter(
        (pl.col("county_fips") == BRANTLEY)
        & (pl.col("year") == 2013)
        & (pl.col(bp.PAYER_COL) == "unknown")
    )
    if brantley[COUNT].to_list() != [None]:
        raise ValueError(f"Brantley 2013's 0-of-0 count is not masked: {brantley}")
    out = {
        **pre,
        **bp.gap_facts(gold, SETTING),
        **served_zero_facts(gold, unknown),
        "missing": missing,
        "race_mask": race,
        "highest_county_1000_births_newest": {
            k: big.row(0, named=True)[k] for k in ("county_fips", KEY_METRIC, BIRTHS)
        },
        "lowest_county_1000_births_newest": {
            k: big.row(-1, named=True)[k] for k in ("county_fips", KEY_METRIC, BIRTHS)
        },
        "lowest_county_100_births": {
            k: lowest.row(0, named=True)[k]
            for k in ("year", "county_fips", KEY_METRIC, BIRTHS)
        },
    }
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 6. Contract prose
# =============================================================================

TITLE = "Breastfeeding at Hospital Discharge"
SUMMARY = (
    "Percent of live births breastfed at hospital discharge (among births of "
    "known status), by the mother's race and age and the payer, Georgia and its "
    f"counties, {YEARS_TEXT} (DPH OASIS)."
)


def _pct(x: float, places: int = 1) -> str:
    return f"{x * 100:.{places}f}%"


def description_text() -> str:
    ga = GEORGIA_2025
    return (
        'Live births breastfed at hospital discharge (OASIS: births "reported to '
        'be breastfed upon discharge", from the birth certificate) to '
        "Georgia-resident mothers, by the mother's county of residence, Georgia "
        f"and each of its 159 counties, {YEARS_TEXT}: overall, by the mother's "
        "race and ethnicity, by the mother's age and by the payer for the "
        "delivery (never crossed), from Georgia DPH's OASIS. Key metric: OASIS's "
        "percent of the group's births of known breastfeeding status that were "
        "breastfed, as a proportion, with the births breastfed and all births "
        f"beside it. Georgia {ga['year']}: {_pct(ga[KEY_METRIC], 2)} of births "
        f"were breastfed at discharge ({ga[COUNT]:,} of {ga[BIRTHS]:,} births, "
        f"{GEORGIA_LEFT_OUT[ga['year']]:,} of them of unknown status and left "
        f"out of the percent); {_pct(BLACK_2025[KEY_METRIC])} for black mothers "
        f"and {_pct(WHITE_2025[KEY_METRIC])} for white mothers; "
        f"{_pct(MEDICAID_2025[KEY_METRIC])} of Medicaid-paid births and "
        f"{_pct(PRIVATE_2025[KEY_METRIC])} of privately insured ones; "
        f"{_pct(TEEN_2025[KEY_METRIC])} for mothers aged 15-17. OASIS publishes "
        "no breastfeeding figure before "
        f"{FIRST_YEAR}. Use it for breastfeeding at discharge by county, race, "
        "mother's age or payer and over time. The births topic counts the same "
        "births (its num_births equals this topic's); birth outcomes, prenatal "
        "care and tobacco use are other topics."
    )


def jump_sentence(f: dict) -> str:
    fa, lo, cl = FAYETTE_JUMP, LOWNDES_JUMP, CLARKE_JUMP
    return (
        f"{f['jump_county_years']} county-years with {JUMP_MIN_BIRTHS}+ births move "
        f"by more than {JUMP_POINTS * 100:.0f} percentage points from the year "
        f"before ({f['jump_counties']} counties): Fayette {_pct(fa[2014])} in 2014, "
        f"{_pct(fa[2015])} in 2015 and {_pct(f['fayette_from_2018_min'])}-"
        f"{_pct(f['fayette_from_2018_max'])} since 2018; Lowndes {_pct(lo[2019])} "
        f"in 2019, {_pct(lo[2020])} in 2020; Clarke {_pct(cl[2023])}, "
        f"{_pct(cl[2024])} and {_pct(cl[2025])} in 2023-2025. Our reading: the "
        "delivering hospital's recording, not a change in breastfeeding, so "
        "compare a county's years with care."
    )


def unknown_sentence(f: dict) -> str:
    n, s = GEORGIA_LEFT_OUT, f["georgia_unknown_share"]
    later = [n[y] for y in SERVED_YEARS if y > 2015]
    return (
        "OASIS leaves births of unknown breastfeeding status out of the "
        "percent's denominator (its definition), in every year: Georgia had "
        f"{n[2013]:,} ({float(s['2013']):.1%}) in 2013, {n[2014]:,} "
        f"({float(s['2014']):.1%}) in 2014, {n[2015]:,} ({float(s['2015']):.1%}) in "
        f"2015, then {min(later):,}-{max(later):,} a year (at most "
        f"{f['georgia_unknown_share_after']:.1%}). So the percent is above "
        f"{COUNT} / {BIRTHS} (for Georgia by {f['georgia_points_min']:.2f}-"
        f"{f['georgia_points_max']:.2f} percentage points, most in 2013) and neither "
        "count is its numerator or denominator; the births of known status are "
        "not published. OASIS's over-20%-missing rule, which withholds "
        f"2000-{FIRST_YEAR - 1}, applies to whole years, not counties (our "
        "reading): "
        + " and ".join(
            f"{k} counties in {y}" for y, k in sorted(f["counties_over_fifth"].items())
        )
        + " have more than 20% unknown (Glynn 2013: "
        f"{f['county_unknown_max']:.1%}; OASIS shows {GLYNN_2013[COUNT]} breastfed "
        f"of {GLYNN_2013_KNOWN} known among {GLYNN_2013[BIRTHS]} births, "
        f"{_pct(GLYNN_2013[KEY_METRIC])}), none after (at most "
        f"{f['county_unknown_max_later']:.1%}). We apply the rule per row: "
        "those county totals, and every other row over 20%, are masked "
        "(below)."
    )


def withheld_sentence() -> str:
    return (
        f"OASIS codes every breastfeeding count and percent of 2000-{FIRST_YEAR - 1} "
        f"{TOO_MANY_MISSING} (too many missing records, over 20%), so the topic "
        f"starts in {FIRST_YEAR}. The item (is the infant being breastfed at "
        "discharge?) is on the revised birth certificate Georgia adopted in "
        "mid-2007 (per OASIS); our reading is that it was not collected before "
        "then and was too incomplete through 2012."
    )


def zero_sentence(f: dict) -> str:
    z, b = GLYNN_ZERO, BRANTLEY_ZERO
    m = f["missing"]
    return (
        "OASIS shows 0% wherever a group has births but none breastfed, even "
        "when none of them had a known status. Where OASIS's other rows prove "
        "that none had (the place's births of known status are all in the "
        "breakdown's other groups), the percent and its count are NULL: 0 of 0 "
        "is undefined, and every one of those births is of unknown status "
        f"(our masks, {f['zero_rows_no_known_status_masked']:,} rows, such as "
        f"Brantley's {b[BIRTHS]} births of unknown payer in 2013). Where they "
        "prove over 20% of its births of unknown status, the percent and count "
        f"are NULL (the 20% mask below, {m['bounded_zero_rows']:,} such 0% rows: "
        f"Glynn's {z[BIRTHS]} births of unknown payer in 2013 show 0%, and at most "
        f"{GLYNN_ZERO_KNOWN_AT_MOST} of them had a known status). Elsewhere, in a "
        "place and year with births of unknown status, a 0% can still rest on "
        f"few births of known status ({f['zero_rows_kept_place_has_unknowns']:,} "
        f"rows, {f['zero_rows_kept_place_has_unknowns_5_plus_births']} with 5+ "
        "births), served as published."
    )


def hall_sentence(f: dict) -> str:
    """Hall's plateau and Georgia's 2024 fall (the reviews' carried
    judgment), from ``hall_facts`` and ``fall_facts``."""
    after = ", ".join(f"{_pct(v)} in {y}" for y, v in f["hall_after"].items())
    return (
        f"Hall's percent sat at {_pct(f['hall_high_min'])}-"
        f"{_pct(f['hall_high_max'])} every year from {SERVED_YEARS[0]} to "
        f"{HALL_LAST_HIGH} ({f['hall_births_min']:,}-{f['hall_births_max']:,} "
        f"births a year), then {after}: probably the delivering hospital's "
        f"recording (our reading). Georgia's percent fell from "
        f"{_pct(f['georgia_before_fall'])} in {FALL_YEAR - 1} to "
        f"{_pct(f['georgia_fall_year'])} in {FALL_YEAR}, falling in "
        f"{f['fall_counties_1000_fell']} of the {f['fall_counties_1000']} counties "
        f"with 1,000+ births; OASIS gives no reason, so read {FALL_YEAR} against "
        "earlier years with care."
    )


def payer_sentence() -> str:
    m, p = bp.MEDICARE_YEARS, bp.PEACHCARE_YEARS
    return (
        "The payer is the principal payer for the delivery on the birth "
        "certificate, recorded in every year here; medicare has births only in "
        f"{' and '.join(map(str, m))} and peachcare only in "
        f"{', '.join(map(str, p[:-1]))} and {p[-1]} (the revised certificate has "
        "no box for either, our reading), so their other years have no births "
        "and no percent."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    withheld = f["rows_with_births_withheld"] / f["rows_with_births"]
    fa = FAYETTE_JUMP
    low, high = (
        f["lowest_county_1000_births_newest"],
        f["highest_county_1000_births_newest"],
    )
    lowest = f["lowest_county_100_births"]
    return (
        "OASIS's percent of a group's live births breastfed at hospital "
        "discharge, among births of known status: births of unknown status are "
        "left out of the denominator, so it is not num_births_breastfed / "
        f"num_births. Only {YEARS_TEXT}: OASIS withholds 2000-{FIRST_YEAR - 1} "
        "(too many records missing). Rows with over 20% of births of unknown "
        "status are NULL (our mask; most in 2013-2014). "
        "Some county series jump, probably with hospital recording (Fayette: "
        f"{_pct(fa[2014])} in 2014, {_pct(fa[2015])} in 2015). NULL on 1-4 "
        "breastfed births. "
        f"{withheld_sentence()} {unknown_sentence(f)} {zero_sentence(f)} "
        f"{jump_sentence(f)} {hall_sentence(f)} "
        f"{bh.SCOPE_SENTENCE} {bp.percent_sentence(SETTING)} "
        f"{bp.one_way_sentence(SETTING)} "
        f"{bp.SUPPRESSION_SENTENCE} {withheld:.0%} of rows with births have no "
        "percent (withheld on 1-4 breastfed births, or NULLed by our masks), "
        "mostly small counties and groups. "
        f"{bp.NO_BIRTHS_SENTENCE} That covers {f['no_births_masked']:,} rows, "
        "mostly small race and age groups and payers. "
        f"{bp.missing_sentence(f['missing'])} "
        f"{bp.race_mask_sentence(f['race_mask'])} {bp.RACE_SENTENCE} race_unknown is "
        f"{f['georgia_race_unknown_share_min']:.1%}-"
        f"{f['georgia_race_unknown_share_max']:.1%} of Georgia's births and at "
        f"most {f['county_race_unknown_share_max']:.0%} of a county's, so the race "
        "groups are comparable across these years. "
        f"{bp.mother_age_sentence(f['missing'])} {payer_sentence()} Small groups "
        "give extreme "
        "percents (0% and 100%), preserved as published. Counties with 1,000+ "
        f"births in {SERVED_YEARS[-1]} range from {_pct(low[KEY_METRIC])} (county "
        f"{low['county_fips']}) to {_pct(high[KEY_METRIC])} (county "
        f"{high['county_fips']}); the lowest with 100+ births is "
        f"{_pct(lowest[KEY_METRIC])} (county {lowest['county_fips']}, "
        f"{lowest['year']}). {SERVED_YEARS[-1]}, the newest year, was added to "
        f"OASIS on {bh.NEWEST_YEAR_ADDED}; OASIS marks no year provisional. "
        f"{bp.add_up_sentence(SETTING, f['missing'], f['race_mask'])} "
        f"{bp.SES_SENTENCE} tract_geoid is always NULL."
    )


def usage_text(f: dict) -> str:
    pts = f["georgia_points_below"]
    return (
        "Pin demographic = 'all', mother_age = 'all' and payer = 'all' for "
        "totals; the three breakdowns are never crossed, so filter one and leave "
        f"the others at 'all'. Compare places, groups or years with {KEY_METRIC}. "
        f"Never average percents across rows, and never use {COUNT} / {BIRTHS} "
        f"as the percent: {BIRTHS} includes births of unknown status, so "
        f"SUM({COUNT}) / SUM({BIRTHS}) runs below OASIS's figure (for Georgia by "
        f"{float(pts['2013']):.1f} points in 2013 and "
        f"{float(pts[str(SERVED_YEARS[-1])]):.2f} in {SERVED_YEARS[-1]}); use "
        "Georgia's own row for the state. The topic starts in "
        f"{FIRST_YEAR} (OASIS withholds earlier years); county figures in "
        "2013-2014 and some county series (Fayette from 2015, Lowndes from 2020, "
        f"Clarke 2024, Hall to {HALL_LAST_HIGH}) reflect recording, and Georgia "
        f"falls in {FALL_YEAR} (limitations). Read directly with DuckDB over "
        "Parquet."
    )


def percent_column(f: dict, codes: dict[str, int]) -> dict:
    """The helper's key-metric column, its description rewritten: the
    denominator is the births of known status, not num_births (decision 3)."""
    ga = GEORGIA_2025
    col = bp.percent_column(
        SETTING,
        label="Percent of Births Breastfed",
        short="Share of births breastfed at hospital discharge",
        what="breastfed at hospital discharge",
        codes=codes,
        masked=f["no_births_masked"],
        components=False,
        example="",
    )
    withheld = codes.get(str(bp.WITHHELD), 0)
    col["null_meaning"] = (
        f"OASIS withholds the percent on 1-4 births breastfed (code {bp.WITHHELD}, "
        f"{withheld:,} rows over all years); where the group had no births at all "
        "in the place (num_births 0), OASIS shows 0 but a percent of no births is "
        f"undefined (our mask, {f['no_births_masked']:,} rows); where OASIS's other "
        "rows prove none of the group's births had a known breastfeeding status, "
        "OASIS shows 0 but 0 of 0 is undefined (our mask, "
        f"{f['zero_rows_no_known_status_masked']:,} rows; the count is NULL "
        "too); "
        f"{bp.missing_null_meaning(f['missing'], clause=True)}"
        f"{bp.race_mask_null_meaning(f['race_mask'])} {bp.RACE_UNKNOWN_NO_PERCENT} "
        "Never recompute a withheld percent from the counts."
    )
    col["description"] = (
        "OASIS's percent of the group's live births breastfed at hospital "
        f"discharge, as a proportion: {COUNT} over the group's births of known "
        "breastfeeding status (the same place, year and group; a mother's age "
        "group, race group or payer divides by its own births). OASIS leaves "
        "births of unknown status out of the denominator in every year, so the "
        f"percent is at least {COUNT} / {BIRTHS} and equal to it only where every "
        "birth's status is known; the births of known status are not published. "
        "Never average percents across rows. A 0 with births can rest on few "
        f"births of known status (limitations). Georgia {ga['year']}: "
        f"{ga[KEY_METRIC]} ({ga[COUNT]:,} breastfed of {ga[BIRTHS]:,} births, "
        f"{GEORGIA_LEFT_OUT[ga['year']]:,} of unknown status)."
    )
    return col


def births_column(f: dict) -> dict:
    """The helper's births column, its description rewritten: not the
    percent's denominator here (decision 3)."""
    col = bp.births_column(SETTING, denominator=False, also="", race=f["race_mask"])
    col["description"] = (
        "Every live birth to mothers resident in the place, in the group "
        "(OASIS's Births), including births whose breastfeeding status is "
        "unknown, so it is not the percent's denominator (the births of known "
        "status, which OASIS does not publish). The same figures as the births "
        "topic's num_births (its demographic and mother_age rows) and "
        "births_by_payer's payer counts. race_unknown is our subtraction."
    )
    return col


def payer_column(f: dict) -> dict:
    """The helper's payer column, its eras rewritten for a topic that starts
    in 2013 (every served year records the revised certificate's payers)."""
    col = bp.payer_column(missing=f["missing"])
    m, p = bp.MEDICARE_YEARS, bp.PEACHCARE_YEARS
    col["description"] = (
        bp.payer_add_up(
            pay.payer_description(
                "for the delivery recorded on the birth certificate",
                bh.DEFINITIONS_URL,
            ),
            masked=bp.counts_masked_in(f["missing"], pay.PAYERS),
        )
        + " Payer rows have demographic and mother_age = 'all' (never crossed). "
        "A payer's percent divides by that payer's own births of known "
        "breastfeeding status. medicare has births only in "
        f"{' and '.join(map(str, m))} and peachcare only in "
        f"{', '.join(map(str, p[:-1]))} and {p[-1]}."
    )
    return col


def column_specs(f: dict, codes: dict[str, int]) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2025,
            "description": (
                f"Calendar year of birth, {YEARS_TEXT} (OASIS publishes no "
                f"breastfeeding figure before {FIRST_YEAR})."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": FULTON,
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
        bp.demographic_column(SETTING),
        bp.mother_age_column(SETTING, f["missing"]),
        payer_column(f),
        percent_column(f, codes),
        bp.count_column(
            SETTING,
            "Live births reported breastfed at hospital discharge (birth "
            "certificate) to mothers resident in the place, in the group.",
            numerator=False,
        )
        | {"null_meaning": bp.count_null_meaning(f["missing"], f["race_mask"])},
        births_column(f),
    ]


# =============================================================================
# 7. Quality checks (§15b)
# =============================================================================


def quality_checks(proof: bp.ProofTally, f: dict) -> list[dict]:
    """The helper's (known-status mode: the row's own proof and the 0-of-0
    bound; the grid's row range over the served years), the payer-eras check
    reworded for 2013-2025, plus no year before 2013."""
    first_year = {
        "name": f"year_from_{FIRST_YEAR}",
        "description": (
            f"OASIS publishes breastfeeding from {FIRST_YEAR} only (every earlier "
            "figure is coded too many missing records)."
        ),
        "dimension": "consistency",
        "query": f"SELECT COUNT(*) FROM {{object}} WHERE year < {FIRST_YEAR}",
        "mustBe": 0,
    }
    checks = bp.quality_checks(
        SETTING,
        proof.max_gap_births,
        missing=f["missing"],
        race=f["race_mask"],
        years=SERVED_YEARS,
    )
    if PAYER_ERAS_CHECK not in {c["name"] for c in checks}:
        raise ValueError("the helper's payer-eras check moved")
    return [
        payer_eras_check(c) if c["name"] == PAYER_ERAS_CHECK else c for c in checks
    ] + [first_year]


# The helper's payer-eras text names 2000-2006 eras and its own decision
# number; the SQL holds for 2013-2025 unchanged, so only the words change.
PAYER_ERAS_CHECK = "payer_recording_eras"


def payer_eras_check(check: dict) -> dict:
    m, p = bp.MEDICARE_YEARS, bp.PEACHCARE_YEARS
    return check | {
        "description": (
            f"medicare has births only in {' and '.join(map(str, m))} and "
            f"peachcare only in {', '.join(map(str, p[:-1]))} and {p[-1]}."
        )
    }


def emit_contract(f: dict, codes: dict[str, int], proof: bp.ProofTally) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(),
        title=TITLE,
        summary=SUMMARY,
        columns=column_specs(f, codes),
        source=(
            f"{bh.SOURCE} (Births Breastfed and Percent Births Breastfed; birth "
            "certificates)"
        ),
        source_url=bh.SOURCE_URL,
        update_frequency="annual",
        year_range=(SERVED_YEARS[0], SERVED_YEARS[-1]),
        limitations=limitations_text(f),
        usage=usage_text(f),
        quality_checks=quality_checks(proof, f),
        # OASIS withholds percents (never counts): NULL means withheld or
        # undefined; a 0 count is OASIS's own zero (its null cell).
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "breastfed babies",
                "breastfed births",
                "breastfeeding rates",
                "nursing newborns",
                "infant feeding",
                "lactation",
                "hospital breastfeeding",
                "maternal health",
                "medicaid breastfeeding",
            ],
            "es": [
                "lactancia materna",
                "dar pecho",
                "amamantar",
                "bebés amamantados",
                "nacimientos amamantados",
                "alimentación infantil",
                "lactancia en hospital",
                "salud materna",
                "lactancia medicaid",
            ],
        },
    )


# =============================================================================
# 8. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    years = bh.check_bronze_years(EXPECTED_YEARS)
    if tuple(years) != EXPECTED_YEARS:
        raise ValueError(f"bronze years {years}, expected {EXPECTED_YEARS}")
    manifest.add_note("withheld_years_rows_checked", check_withheld_years(manifest))
    manifest.add_note("mother_age_list", bh.check_page_mother_ages())
    manifest.add_note("payer_list", bp.check_page_payers())
    gold, codes, proof = bp.build_gold(SETTING, SERVED_YEARS, manifest)
    # §4b masks: no percent without births (decision 9) ran per year in the
    # helper; no percent on a group provably without a birth of known status
    # (decision 5) runs here on the finished gold, before facts and export.
    gold, _ = bp.mask_no_known_status(gold, SETTING, manifest)
    # OASIS's figures (pins, unknown status, zeros, jumps) are checked on
    # that gold, then our 20%-missing mask (Shane, 2026-10-29, decision 4)
    # NULLs the rows with over 20% of births of unknown status.
    pre = facts(gold, manifest, proof)
    unknown = unknown_place_years(gold)
    # Decision 3's race mask (the births topic's share), then decision 4 with
    # its bounded extension and the 0-of-0 rows' counts.
    gold, race = bp.mask_unknown_race(gold, SETTING, manifest)
    gold, missing = bp.mask_missing_share(gold, SETTING, manifest)
    f = masked_facts(gold, manifest, pre, missing, race, unknown)

    spike_result = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(
        gold,
        required_non_null=[
            "year",
            "demographic",
            bh.MOTHER_AGE_COL,
            bp.PAYER_COL,
            BIRTHS,
        ],
    )

    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    bh.export_by_year(gold, GOLD_DIR, SETTING.layout, SERVED_YEARS)
    manifest.write(GOLD_DIR)

    emit_contract(f, codes, proof)

    rows = gold.height
    del gold
    gc.collect()
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {rows:,} rows")


if __name__ == "__main__":
    main()

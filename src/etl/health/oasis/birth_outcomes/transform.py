"""Transform OASIS Births into birth_outcomes.

Low birthweight (under 2,500 grams), very low birthweight (under 1,500
grams) and preterm (under 37 weeks' gestation) births to Georgia-resident
mothers, by the mother's county of residence, Georgia and its 159 counties,
2000-2025: OASIS's percent of the group's births with the outcome (key
metric), the births with the outcome and all births; overall, by the
mother's race and ethnicity (platform race groups), by the mother's age and
by the payer for the delivery, never crossed.

Bronze: the shared directory ``data/bronze/health/oasis/dtt_birth`` (the
Births module's GetData responses; this topic reads the ``none``,
``race-eth``, ``mage``, ``payer`` and ``ses`` requests, one response each a
year), listed in this topic's own ``bronze:`` field in ``topic-status.yaml``
(the sibling percent topics keep the shared ``&id007`` anchor). No population
is read: the percent's denominator is births. Reading, the summary
cross-checks, the one-way race and mother's-age rows, the race residual and
the race recording break are the births helper
``src/etl/health/oasis/_births.py``; the payer rows, the percent proof, the
no-births mask, the shared columns, checks and prose are the births percent
helper ``src/etl/health/oasis/_birth_pct.py`` (written with this topic, for
``breastfeeding``, ``maternal_tobacco_use`` and ``prenatal_care``). This file
supplies the measures, the inexact years, pins, facts and prose.

Measure-family verdict (§2a; the bronze report's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 2, "birth outcome (low/very low
birthweight, preterm)"): each outcome is a characteristic of the same event,
a live birth, recorded on the birth certificate, and its count is a subset
of the births it divides by. Very low birthweight births are a subset of low
birthweight births (checked on every row); preterm overlaps both. The three
are rows of one ``outcome`` categorical (one key metric, the percent), not
three key-metric candidates; ``outcome`` has no total and is ``non_additive``.

Key metric (§4c): ``pct_of_births`` (``proportion``), OASIS's percent / 100.
``num_births_with_outcome`` is its ``metric_component`` numerator and
``num_births`` its denominator (decision 3).

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (pinned:
   ``_births.EXPECTED_YEARS``); 2025 was added to OASIS on 2026-04-30.
2. **Rows.** Georgia and its 159 counties x ``outcome`` (3) x one-way
   breakdowns: ``demographic`` (``all``, seven race groups, ``race_unknown``),
   ``mother_age`` (nine groups) and ``payer`` (the payers served that year,
   from 2008), each total once: 160 x 18-25 x 3 = 8,640-12,000 rows a year
   (270,240 in all). ``race_unknown`` is all minus the seven
   race groups for both counts, with no percent (``_birth_pct`` decision 5).
3. **The percent is each group's births with the outcome over the group's
   own births** (proved on every row of every breakdown, SES included), so
   both published counts are the percent's components. The exception (the
   helper's decision 2, proved): in **2008-2014 for preterm and 2021 for all
   three outcomes** OASIS's denominator leaves out births of unknown
   gestational age or birthweight (Georgia: 65-132 births a year for
   preterm, 32 in 2021; the implied denominator is births minus a whole
   number of births on every such row). There the percent runs at most
   0.011 percentage points above num_births_with_outcome / num_births for
   Georgia and at most 4.5 points in a group of 12 births. The catalog
   ("Percents exclude unknowns") said never to tag births as the
   denominator; the data shows it is the denominator in every other year,
   so it is tagged, with the exception in ``limitations``, the births
   column's description and a quality check bounding it. Untagging is a
   carried owner judgment (data-review-codex Fix 1 of 2026-10-30, untag:
   rejected here as a fix and kept as that judgment; the gap is at most
   0.011 points for Georgia).
4. **Payer and SES percents are valid** (each group's own births, decision
   3), unlike OASIS's payer and SES *rates*. **Payer is a one-way
   categorical** (as ``preventable_hospitalizations`` does); the payer is
   recorded only from 2008, so payer rows start then (decision 5c, below).
   SES rows stay in bronze (no SES demographic
   category yet).
5. **Withheld percents.** OASIS codes the percent ``-5`` exactly on 1-4
   births with the outcome (NULL); no other code appears and no count is
   ever coded. ``null`` is zero.
6. **No births, no percent** (our mask, §4b, the helper's decision 4): where
   a group had no births in the place OASIS shows a percent of 0; NULL,
   counted per outcome and year on the manifest.
7. **Preterm's series breaks in 2008**: Georgia's preterm percent is 14.1%
   in 2006 and 2007 and 11.9% in 2008, while low birthweight holds (9.5% and
   9.6%); the county spread narrows the same year. Our reading: the revised
   birth certificate (mid-2007, the payer's own break) changed how
   gestational age is recorded. Caveated inside Data Talk's cut and pinned;
   not masked.
8. **The 2007-2008 race recording break** (``_births``' prose and pins: the
   same births as every births topic) is caveated, not masked.
9. **Pinned figures** (``PINS``, ``GEORGIA_LEFT_OUT``, the race break and
   preterm pins): Georgia's 2025 low birthweight percent (10.02%, 12,542 of
   125,143 births) and Fulton's (11.46%), among others. A re-pull that moves
   one stops the run.
10. **Tennessee-border birthweight** (data-review-claude Fix 1): in
    Catoosa, Dade and Walker in 2008-2010 and 2012, OASIS's low and very low
    birthweight figures are inflated by births with no recorded race or
    ethnicity (8-15% very low birthweight against 2-3% in 2011; probably
    records of births in Tennessee hospitals, our reading). Their very low
    birthweight percents (4.9-8.4%) include the four highest of any
    county-year with 100+ births. Caveated inside Data Talk's cut, pinned
    (``BORDER_VLBW``) and checked (``border_facts``); not masked (a judgment
    item).

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read; each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is a whole number of
copies of rows x measures and every copy agrees with the first. Rows per
response are on the manifest (``files_processed``); every decoded row not
carried to gold is recorded as filtered with its reason. Each kept wide row
becomes three gold rows (one per outcome).

Dedup tie-break: a documented no-op. Each (year, place, demographic,
mother_age, payer, outcome) is built once; ``sort_col`` = ``num_births``
would keep the published births were a key ever repeated, and the collision
guard runs first (``_births.finish_year``).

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
Here the 20% mask NULLs no row (OASIS's denominator leaves out at most a
few births of unknown birthweight or gestational age).

**Decision 3, the race mask** (Shane, 2026-10-29; the orchestrator's scope
ruling of 2026-10-30: every OASIS topic with race rows, the percent topics
by the births topic's share; ``_birth_pct.mask_unknown_race``): where
race_unknown is more than 20% of a place-year's births, every race group's
percent, count and ``num_births`` are NULL on every outcome, so this topic's
``num_births`` equals the births topic's, NULLs included (data-review-claude
Fix 2 and Judgment Call 1). Applied after the pins, before the 20%-missing
mask; the facts the prose quotes are the served gold's. Checks: no race
figure over the threshold, ``num_births`` and the count NULL only where a
mask applies (data-review-claude Fix 1; the count's NULLs pinned to the
masks' tallies).

**The round-2 reviews (2026-10-30)**, data-review-claude Fixes 1-4, all in
the shared helpers or their wiring: the county race break quotes Tift's
masked 2011 figures as OASIS's and ends with ``_births.RACE_MASKED_NOTE``
(those county-years' race groups are NULL here); the mother's age and payer
sentences no longer say the 20%-missing mask NULLs some counts, since it
NULLs none here (``_birth_pct.mother_age_sentence`` and the columns read
its facts); the add-up checks gain their bounded form
(``_birth_pct._partition_bounded``, ``_counties_bounded``), so a race
group's county sums stay tested in the race-masked years; and the pooling
sentences (``usage``, the percent's description) say a race group's pool
across counties leaves out the county-years the race mask NULLs.

§4b masks: decision 6, the 20%-missing mask and the race mask. Percents
above 1 cannot occur (count <= births is checked); counts are whole and
>= 0. Extreme-but-conceivable percents (1.0 for 5 of 5 births in a small
group) are preserved as published.

Quality checks authored (§15b): the helper's (percent = count / births,
bounded in the inexact years; withheld on 1-4 and published otherwise; no
percent without births; race_unknown without one; count <= births; births
the same on every outcome; one breakdown per row; race groups, mother's ages
and payers add to all and counties to Georgia for both counts where
published; payer rows only in their years; the full grid; the 20%-missing
mask; tract_geoid NULL; year >= 2000), plus very low birthweight
within low birthweight.

Usage:
    uv run python -m src.etl.health.oasis.birth_outcomes.transform
"""

from __future__ import annotations

import gc
import logging
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _birth_pct as bp
from src.etl.health.oasis import _births as bh
from src.etl.health.oasis import _rate_topic as rt
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "birth_outcomes"
BRONZE_DIR = bh.BIRTH_DIR
GOLD_DIR = Path("data/gold/health/birth_outcomes")

EXPECTED_YEARS = bh.EXPECTED_YEARS
YEARS_TEXT = bh.YEARS_TEXT

LBW, VLBW, PRETERM = "low_birthweight", "very_low_birthweight", "preterm"
PRETERM_INEXACT = (*range(2008, 2015), 2021)

# OASIS's measures (decision 3: the years whose denominator leaves births
# out are proved, not assumed).
SETTING = bp.BirthPctTopic(
    measures=(
        bp.PercentMeasure(
            LBW,
            "Low Birthweight Births <2,500 grams",
            "Percent Low Birthweight <2,500 grams",
            "low birthweight (under 2,500 grams)",
            inexact_years=(2021,),
        ),
        bp.PercentMeasure(
            VLBW,
            "Very Low Birthweight Births <1,500 grams",
            "Percent Very Low Birthweight Births <1,500 grams",
            "very low birthweight (under 1,500 grams)",
            inexact_years=(2021,),
        ),
        bp.PercentMeasure(
            PRETERM,
            "Premature Births <37 Weeks Gestation",
            "Percent Premature Births <37 Weeks Gestation",
            "preterm (under 37 weeks' gestation)",
            inexact_years=PRETERM_INEXACT,
        ),
    ),
    category_col="outcome",
    pct_col="pct_of_births",
    count_col="num_births_with_outcome",
    payer=True,
)
KEY_METRIC = SETTING.pct_col
COUNT = SETTING.count_col
BIRTHS = bp.BIRTHS
OUTCOME = SETTING.category_col
OUTCOMES = SETTING.values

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

FULTON = "13121"
pin = bp.state_pin

# Probe figures: Georgia's 2025 low birthweight percent and Fulton's.
GEORGIA_LBW = pin(2025, LBW, **{KEY_METRIC: 0.1002, COUNT: 12_542, BIRTHS: 125_143})
FULTON_LBW = bp.county_pin(
    FULTON, 2025, LBW, **{KEY_METRIC: 0.1146, COUNT: 1_253, BIRTHS: 10_932}
)
# The race and payer gaps the description quotes (2025).
BLACK_LBW = pin(2025, LBW, demographic="black", **{KEY_METRIC: 0.1569, COUNT: 5_915})
WHITE_LBW = pin(2025, LBW, demographic="white", **{KEY_METRIC: 0.0703, COUNT: 3_792})
MEDICAID_LBW = pin(2025, LBW, payer="medicaid", **{KEY_METRIC: 0.1229, COUNT: 6_129})
PRIVATE_LBW = pin(
    2025, LBW, payer="private_insurance", **{KEY_METRIC: 0.0863, COUNT: 4_951}
)
PINS: list[dict] = [
    GEORGIA_LBW,
    FULTON_LBW,
    BLACK_LBW,
    WHITE_LBW,
    MEDICAID_LBW,
    PRIVATE_LBW,
    pin(2025, VLBW, **{KEY_METRIC: 0.0174, COUNT: 2_175}),
    pin(2025, PRETERM, **{KEY_METRIC: 0.1188, COUNT: 14_867}),
    bp.county_pin(FULTON, 2025, PRETERM, **{KEY_METRIC: 0.1198, COUNT: 1_310}),
    pin(2000, LBW, **{KEY_METRIC: 0.0863, COUNT: 11_416, BIRTHS: 132_286}),
    pin(2025, PRETERM, mother_age="45_55", **{KEY_METRIC: 0.2761, COUNT: 90}),
    # An inexact year: OASIS's 10.61% against 13,148 / 123,971 = 10.606%.
    pin(2021, LBW, **{KEY_METRIC: 0.1061, COUNT: 13_148, BIRTHS: 123_971}),
    *bh.RACE_BREAK_PINS,
]
# Decision 7: Georgia's preterm percent across the 2008 break, and low
# birthweight's, which holds.
PRETERM_BREAK = {2006: 0.1416, 2007: 0.1410, 2008: 0.1187}
LBW_ACROSS_BREAK = {2007: 0.0952, 2008: 0.0957}
PINS += [pin(y, PRETERM, **{KEY_METRIC: v}) for y, v in PRETERM_BREAK.items()]
PINS += [pin(y, LBW, **{KEY_METRIC: v}) for y, v in LBW_ACROSS_BREAK.items()]

# Decision 3: Georgia's births OASIS's denominator leaves out (its total row).
GEORGIA_LEFT_OUT: dict[str, dict[int, int]] = {
    LBW: {2021: 32},
    VLBW: {2021: 32},
    PRETERM: {
        2008: 132,
        2009: 110,
        2010: 117,
        2011: 73,
        2012: 65,
        2013: 97,
        2014: 76,
        2021: 32,
    },
}

# Decision 10 (data-review-claude Fix 1): in the Tennessee-border counties
# (``_births.BORDER_COUNTIES``) OASIS's birthweight figures of these years are
# inflated by births with no recorded race or ethnicity. Pinned per county and
# year: very low birthweight births and percent on the all row, then
# race_unknown's very low birthweight births and births. A re-pull that moves
# one stops the run.
BORDER_YEARS = (2008, 2009, 2010, 2012)
BORDER_VLBW: dict[tuple[str, int], tuple[int, float, int, int]] = {
    ("13047", 2008): (44, 0.0575, 40, 484),
    ("13047", 2009): (65, 0.0802, 62, 593),
    ("13047", 2010): (51, 0.0710, 48, 481),
    ("13047", 2012): (58, 0.0744, 56, 499),
    ("13083", 2008): (15, 0.0838, 15, 102),
    ("13083", 2009): (10, 0.0578, 10, 135),
    ("13083", 2010): (8, 0.0602, 8, 88),
    ("13083", 2012): (11, 0.0615, 11, 118),
    ("13295", 2008): (40, 0.0494, 39, 380),
    ("13295", 2009): (45, 0.0593, 41, 462),
    ("13295", 2010): (46, 0.0654, 42, 421),
    ("13295", 2012): (39, 0.0530, 33, 377),
}
# 2011, between the inflated years: race_unknown's very low birthweight births
# and births (the same kind of records, at an ordinary share).
BORDER_2011_UNKNOWN = {"13047": (14, 546), "13083": (3, 139), "13295": (13, 406)}
# The three counties' very low birthweight percent is above this exactly in
# BORDER_YEARS (checked in facts).
BORDER_VLBW_FLAG = 0.045
# Low birthweight: Catoosa's and Walker's 2009 percents.
BORDER_LBW = {("13047", 2009): (135, 0.1667), ("13295", 2009): (123, 0.1621)}
for (fips, year), (n, share, un, ub) in BORDER_VLBW.items():
    PINS.append(bp.county_pin(fips, year, VLBW, **{KEY_METRIC: share, COUNT: n}))
    PINS.append(
        bp.county_pin(
            fips, year, VLBW, demographic=rt.RACE_UNKNOWN, **{COUNT: un, BIRTHS: ub}
        )
    )
for fips, (un, ub) in BORDER_2011_UNKNOWN.items():
    PINS.append(
        bp.county_pin(
            fips, 2011, VLBW, demographic=rt.RACE_UNKNOWN, **{COUNT: un, BIRTHS: ub}
        )
    )
for (fips, year), (n, share) in BORDER_LBW.items():
    PINS.append(bp.county_pin(fips, year, LBW, **{KEY_METRIC: share, COUNT: n}))

# =============================================================================
# 4. Facts quoted in the prose
# =============================================================================


def _totals(gold: pl.DataFrame) -> pl.DataFrame:
    return gold.filter(
        (pl.col("demographic") == "all")
        & (pl.col(bh.MOTHER_AGE_COL) == "all")
        & (pl.col(bp.PAYER_COL) == "all")
    )


def check_georgia_left_out(proof: bp.ProofTally) -> None:
    """Decision 3: Georgia's births left out of OASIS's denominator are the
    pinned figures, and none in any other year."""
    for outcome, pinned in GEORGIA_LEFT_OUT.items():
        seen = {int(y): n for y, n in proof.georgia_gap[outcome].items() if n}
        if seen != pinned:
            raise ValueError(
                f"{outcome}: Georgia's births left out of the denominator are "
                f"{seen}, documented {pinned}; update the prose."
            )


def border_facts(gold: pl.DataFrame) -> dict:
    """Decision 10's figures, checked: the three counties' very low
    birthweight percent is above BORDER_VLBW_FLAG exactly in BORDER_YEARS, and
    their four highest are the four highest of any county-year with 100+
    births. Georgia's excess is our estimate: race_unknown's very low
    birthweight births in the inflated county-years beyond Georgia's own
    share of the year."""
    totals = _totals(gold).filter(
        pl.col("county_fips").is_not_null() & (pl.col(OUTCOME) == VLBW)
    )
    border = totals.filter(pl.col("county_fips").is_in(list(bh.BORDER_COUNTIES)))
    flagged = border.filter(pl.col(KEY_METRIC) > BORDER_VLBW_FLAG)
    if set(flagged.select("county_fips", "year").iter_rows()) != set(BORDER_VLBW):
        raise ValueError(f"border-county birthweight years moved: {flagged}")
    other_max = border.filter(~pl.col("year").is_in(BORDER_YEARS))[KEY_METRIC].max()
    top4 = totals.filter(pl.col(BIRTHS) >= 100).sort(
        KEY_METRIC, descending=True, nulls_last=True
    )
    top4 = set(top4.head(4).select("county_fips", "year").iter_rows())
    if not top4 <= set(BORDER_VLBW):
        raise ValueError(f"the highest county VLBW percents moved: {top4}")
    state = _totals(gold).filter(
        pl.col("county_fips").is_null() & (pl.col(OUTCOME) == VLBW)
    )
    share = dict(state.select("year", COUNT / pl.col(BIRTHS)).iter_rows())
    births = dict(state.select("year", BIRTHS).iter_rows())
    excess: dict[int, float] = {}
    for (_, year), (_, _, un, ub) in BORDER_VLBW.items():
        excess[year] = excess.get(year, 0.0) + un - ub * share[year]
    points = {y: e * 100 / births[y] for y, e in excess.items()}
    unknown = [un / ub for (_, _, un, ub) in BORDER_VLBW.values()]
    unknown_2011 = [un / ub for un, ub in BORDER_2011_UNKNOWN.values()]
    all_births = {
        (f, y): n
        for f, y, n in border.select("county_fips", "year", BIRTHS).iter_rows()
    }
    unknown_share = [ub / all_births[k] for k, (_, _, _, ub) in BORDER_VLBW.items()]
    shares = [v[1] for v in BORDER_VLBW.values()]
    return {
        "vlbw_min": min(shares),
        "vlbw_max": max(shares),
        "vlbw_other_years_max": float(other_max),
        "unknown_vlbw_min": min(unknown),
        "unknown_vlbw_max": max(unknown),
        "unknown_vlbw_2011_min": min(unknown_2011),
        "unknown_vlbw_2011_max": max(unknown_2011),
        "unknown_births_share_min": min(unknown_share),
        "unknown_births_share_max": max(unknown_share),
        "georgia_excess_points": {str(y): round(v, 3) for y, v in points.items()},
    }


def check_no_births(gold: pl.DataFrame, manifest: TransformManifest) -> None:
    """The no-births mask, before the race mask NULLs any births: the
    manifest's cells are exactly the gold rows with no births that would
    otherwise carry OASIS's 0 (race_unknown has no percent at all)."""
    masked = bp.no_births_masked(manifest, SETTING)
    gaps = bp.gap_facts(gold, SETTING)
    unmasked = gaps["no_births_rows"] - gaps["no_births_rows_by_slice"].get(
        rt.RACE_UNKNOWN, 0
    )
    if masked != unmasked:
        raise ValueError(f"no-births mask: manifest {masked}, gold {unmasked}")


def facts(
    gold: pl.DataFrame, manifest: TransformManifest, proof: bp.ProofTally
) -> dict:
    """Data-derived figures the prose quotes (on the masked gold), checked and
    put on the manifest; the pins are checked before the 20%-missing mask."""
    check_georgia_left_out(proof)
    eras = bp.check_payer_eras(gold, SETTING)
    manifest.add_note("payer_recording_eras", eras)
    masked = bp.no_births_masked(manifest, SETTING)
    gaps = bp.gap_facts(gold, SETTING)
    # Very low birthweight births are inside low birthweight on every row.
    wide = gold.pivot(
        on=OUTCOME,
        index=[k for k in NATURAL_KEYS if k != OUTCOME],
        values=COUNT,
    )
    if wide.filter(pl.col(VLBW) > pl.col(LBW)).height:
        raise ValueError("very low birthweight births exceed low birthweight")
    totals = _totals(gold)
    state = totals.filter(pl.col("county_fips").is_null())
    # Georgia's gap between OASIS's percent and the counts' ratio in the
    # inexact years (percentage points).
    state_gap = state.with_columns(
        gap=(pl.col(KEY_METRIC) - pl.col(COUNT) / pl.col(BIRTHS)) * 100
    )
    big = totals.filter(
        pl.col("county_fips").is_not_null()
        & (pl.col(BIRTHS) >= 1000)
        & (pl.col(OUTCOME) == LBW)
    ).sort(KEY_METRIC, descending=True)
    top = big.row(0, named=True)
    low = big.row(-1, named=True)
    highest = gold.sort(KEY_METRIC, descending=True, nulls_last=True).row(0, named=True)
    series = {
        o: {
            str(y): round(v, 4)
            for y, v in state.filter(pl.col(OUTCOME) == o)
            .sort("year")
            .select("year", KEY_METRIC)
            .iter_rows()
        }
        for o in OUTCOMES
    }
    out = {
        **gaps,
        "no_births_masked": masked,
        "georgia_gap_points_max": round(float(state_gap["gap"].max()), 4),
        "georgia_series": series,
        "highest_county_lbw_1000_births": {
            k: top[k] for k in ("year", "county_fips", KEY_METRIC, COUNT, BIRTHS)
        },
        "lowest_county_lbw_1000_births": {
            k: low[k] for k in ("year", "county_fips", KEY_METRIC, COUNT, BIRTHS)
        },
        "highest_percent": {
            k: highest[k] for k in NATURAL_KEYS + METRIC_COLUMNS if k != "tract_geoid"
        },
        **bp.race_break_facts(gold, SETTING),
        "border": border_facts(gold),
    }
    if highest[BIRTHS] > 10:
        raise ValueError(f"the highest percent is no longer a tiny group's: {highest}")
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Birth Outcomes (Low Birthweight and Preterm Births)"
SUMMARY = (
    "Percent of live births that are low birthweight, very low birthweight or "
    "preterm, by the mother's race and age and the payer, Georgia and its "
    f"counties, {YEARS_TEXT} (DPH OASIS)."
)


def _pct(x: float, places: int = 1) -> str:
    return f"{x * 100:.{places}f}%"


def description_text() -> str:
    ga, black, white = GEORGIA_LBW, BLACK_LBW, WHITE_LBW
    medicaid, private = MEDICAID_LBW, PRIVATE_LBW
    return (
        "Low birthweight (under 2,500 grams), very low birthweight (under 1,500 "
        "grams, a subset of low birthweight) and preterm (under 37 weeks' "
        "gestation) births to Georgia-resident mothers, by the mother's county of "
        f"residence, Georgia and each of its 159 counties, {YEARS_TEXT}: overall, "
        "by the mother's race and ethnicity, by the mother's age and by the "
        "payer for the delivery (never crossed), from Georgia DPH's OASIS. Key "
        "metric: OASIS's percent of the group's births with the outcome, as a "
        "proportion, with the births with the outcome and all births beside it. "
        f"Georgia {EXPECTED_YEARS[-1]}: {_pct(ga[KEY_METRIC], 2)} of births were "
        f"low birthweight ({ga[COUNT]:,} of {ga[BIRTHS]:,}); "
        f"{_pct(black[KEY_METRIC])} for black mothers and "
        f"{_pct(white[KEY_METRIC])} for white mothers; "
        f"{_pct(medicaid[KEY_METRIC])} of Medicaid-paid births and "
        f"{_pct(private[KEY_METRIC])} of privately insured ones. Use it for "
        "low birthweight and preterm birth by county, race, mother's age or "
        "payer and over time. The births topic counts the same births (its "
        "num_births equals this topic's, NULLs included); prenatal care, "
        "tobacco use, "
        "breastfeeding and infant deaths are other topics."
    )


def border_sentence(b: dict) -> str:
    """Decision 10 in prose, from ``border_facts``."""
    g = b["georgia_excess_points"].values()
    return (
        "In Catoosa, Dade and Walker (the Tennessee border) in 2008-2010 and "
        "2012, OASIS's birthweight figures are inflated by births with no recorded "
        f"race or ethnicity ({b['unknown_births_share_min']:.0%}-"
        f"{b['unknown_births_share_max']:.0%} of each county's births in those "
        "years; probably records of births in Tennessee hospitals, our reading): "
        f"{b['unknown_vlbw_min']:.1%}-{b['unknown_vlbw_max']:.1%} of those births "
        f"are very low birthweight, against {b['unknown_vlbw_2011_min']:.1%}-"
        f"{b['unknown_vlbw_2011_max']:.1%} in 2011. So the counties' very low "
        f"birthweight percents are {b['vlbw_min']:.1%}-{b['vlbw_max']:.1%} in those "
        f"years (at most {b['vlbw_other_years_max']:.1%} in any other year), "
        "among them the four highest of any county-year with 100+ births, and "
        "their low "
        "birthweight percents run high too; the all, mother's age and payer rows "
        "carry it, the race groups do not (the excess is in race_unknown, which "
        "has no percent). Georgia's very low birthweight percent runs about "
        f"{min(g):.2f}-{max(g):.2f} percentage points high in those years (our "
        "estimate)."
    )


def limitations_text(f: dict, proof: bp.ProofTally) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    withheld = f["rows_with_births_withheld"] / f["rows_with_births"]
    pb = PRETERM_BREAK
    race_break = bh.race_break_prose(f)
    top, low = f["highest_county_lbw_1000_births"], f["lowest_county_lbw_1000_births"]
    return (
        "OASIS's percent of a group's live births that are low birthweight (under "
        "2,500 g), very low birthweight (under 1,500 g, inside low) or preterm "
        "(under 37 weeks), not a rate per resident. The outcomes overlap: never add "
        "them. NULL on 1-4 such births. Preterm breaks in 2008 (Georgia "
        f"{_pct(pb[2007])} to {_pct(pb[2008])}): compare from 2008. Compare race "
        f"groups from {bh.RACE_SETTLED_FROM} (Georgia) or "
        f"{bh.RACE_COUNTY_SETTLED_FROM} (counties); NULL where over 20% lack race "
        "(our mask). Birthweight in "
        "Catoosa, Dade and Walker is inflated in 2008-2010 and 2012. "
        f"{bh.SCOPE_SENTENCE} {bp.PERCENT_SENTENCE} {bp.one_way_sentence(SETTING)} "
        f"{bp.SUPPRESSION_SENTENCE} {withheld:.0%} of rows with births have no "
        "percent, mostly small counties and groups. "
        f"{bp.NO_BIRTHS_SENTENCE} That covers {f['no_births_masked']:,} rows "
        "over all outcomes, mostly small race and age groups and payers. "
        f"{bp.missing_sentence(f['missing'], known_status=False)} "
        f"{bp.inexact_sentence(SETTING, proof, 'birthweight or gestational age')} "
        f"{border_sentence(f['border'])} "
        "The preterm break: Georgia's preterm percent was "
        f"{_pct(pb[2006])} in 2006 and {_pct(pb[2007])} in 2007, then "
        f"{_pct(pb[2008])} in 2008, while low birthweight held "
        f"({_pct(LBW_ACROSS_BREAK[2007])} and {_pct(LBW_ACROSS_BREAK[2008])}); "
        "our reading is that the revised birth certificate (mid-2007) changed how "
        "gestational age is recorded, so preterm figures before 2008 are not "
        "comparable with later ones. "
        f"{race_break} {bp.race_mask_sentence(f['race_mask'])} "
        f"{bp.RACE_SENTENCE} {bp.mother_age_sentence(f['missing'])} "
        f"{bp.PAYER_ERA_SENTENCE} Small groups give extreme percents (up to "
        f"{f['highest_percent'][KEY_METRIC]:.0%} of {f['highest_percent'][BIRTHS]} "
        "births), preserved as published. Counties with 1,000+ births range from "
        f"{_pct(low[KEY_METRIC])} low birthweight (county {low['county_fips']}, "
        f"{low['year']}) to {_pct(top[KEY_METRIC])} (county {top['county_fips']}, "
        f"{top['year']}). {EXPECTED_YEARS[-1]}, the newest year, was added to OASIS "
        f"on {bh.NEWEST_YEAR_ADDED}; OASIS marks no year provisional. "
        f"{bp.add_up_sentence(SETTING, f['missing'], f['race_mask'])} "
        f"{bp.SES_SENTENCE} tract_geoid is always NULL."
    )


def usage_text(f: dict) -> str:
    """How to query and combine; the pooling sentence names the county-years
    the race mask leaves out of a race group's pool (data-review-claude Fix 4,
    2026-10-30 round 2)."""
    race = f["race_mask"]
    return (
        f"Pin one {OUTCOME} (there is no total; low_birthweight is the usual "
        "headline), then demographic = 'all', mother_age = 'all' and payer = "
        "'all' for totals; the three breakdowns are never crossed, so filter one "
        "and leave the others at 'all'. Compare places, groups or years with "
        f"{KEY_METRIC}. Combine places, years or groups within one outcome as "
        f"SUM({COUNT}) / SUM({BIRTHS}) over rows where both are published, never "
        "an average of percents (in the years OASIS leaves births of unknown "
        "value out, this is a hair below OASIS's own figure)"
        + (bp.race_pool_clause(race) if race["place_years"] else "")
        + f". Never add {COUNT} or {BIRTHS} across outcomes. The birthweight "
        "figures of Catoosa, Dade and Walker in 2008-2010 and 2012 are inflated "
        "(limitations). Compare preterm from 2008, race groups from 2010 "
        "(Georgia) or 2013 (counties), payers from 2008. Read directly with "
        "DuckDB over Parquet."
    )


def outcome_column() -> dict:
    return {
        "name": OUTCOME,
        "type": "string",
        "nullable": False,
        "example": LBW,
        # Authored, in headline order: no total, so consumers pick one value
        # and low_birthweight is the one most asked about.
        "validValues": OUTCOMES,
        "short_description": "Birth outcome (low / very low birthweight, preterm)",
        "description": (
            "The birth outcome: low_birthweight (birthweight under 2,500 grams), "
            "very_low_birthweight (under 1,500 grams, so every very low "
            "birthweight birth is also a low birthweight birth) and preterm "
            "(under 37 completed weeks of gestation; OASIS's Premature Births). "
            "The outcomes overlap (many preterm births are low birthweight) and "
            "have no total: never add them. Definitions: "
            f"{bh.DEFINITIONS_URL}."
        ),
    }


def column_specs(f: dict, codes: dict[str, int]) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2025,
            "description": f"Calendar year of birth, {YEARS_TEXT}.",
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
        bp.payer_column(missing=f["missing"]),
        outcome_column(),
        percent_column(f, codes),
        count_column(f),
        births_column(f),
    ]


def births_column(f: dict) -> dict:
    """The helper's births column (the percent's denominator, decision 3),
    with OASIS's few left-out births named (the carried owner judgment) and
    the race mask's NULLs."""
    col = bp.births_column(
        SETTING,
        denominator=True,
        also="the births topic's num_births (its demographic and mother_age "
        "rows, NULL on the same race-group rows) and births_by_payer's payer "
        "counts (this topic's payer rows and births_by_payer both start in "
        "2008)",
        race=f["race_mask"],
    )
    col["description"] += (
        " It is the percent's denominator except where OASIS's own leaves out "
        "a few births of unknown birthweight or gestational age (preterm "
        "2008-2014 and every outcome in 2021; at most 0.011 percentage points "
        "for Georgia, see limitations)."
    )
    return col


def percent_column(f: dict, codes: dict[str, int]) -> dict:
    """The helper's key metric, with the 20%-missing mask (decision 4) in its
    ``null_meaning``."""
    ga = GEORGIA_LBW
    col = bp.percent_column(
        SETTING,
        label="Percent of Births",
        short="Share of births with the outcome (low birthweight, preterm, ...)",
        what="with the outcome (low birthweight, very low birthweight or preterm)",
        codes=codes,
        masked=f["no_births_masked"],
        components=True,
        race=f["race_mask"],
        example=(
            f"Georgia {ga['year']}, low_birthweight: {ga[KEY_METRIC]} "
            f"({ga[COUNT]:,} of {ga[BIRTHS]:,} births). In preterm 2008-2014 "
            "and every outcome in 2021 OASIS's denominator leaves out births "
            "of unknown gestational age or birthweight, so the percent is "
            "slightly above the counts' ratio there (limitations)."
        ),
    )
    col["null_meaning"] += (
        " "
        + bp.missing_null_meaning(f["missing"], known_status=False)
        + bp.race_mask_null_meaning(f["race_mask"])
    )
    return col


def count_column(f: dict) -> dict:
    col = bp.count_column(
        SETTING,
        "Live births with the outcome to mothers resident in the place, in "
        "the group (low birthweight, very low birthweight or preterm). Very "
        "low birthweight births are also counted as low birthweight; never "
        "sum across outcomes.",
        numerator=True,
    )
    col["null_meaning"] = (
        bp.missing_null_meaning(f["missing"], known_status=False)
        + " race_unknown's count (all minus the race groups) is NULL where the "
        "all row's or a race group's is under that mask."
        + bp.race_mask_null_meaning(f["race_mask"])
    )
    return col


# =============================================================================
# 6. Quality checks (§15b)
# =============================================================================


def quality_checks(proof: bp.ProofTally, f: dict) -> list[dict]:
    keys = ", ".join(k for k in NATURAL_KEYS if k != OUTCOME)
    vlbw_check = {
        "name": "very_low_birthweight_within_low_birthweight",
        "description": (
            "Very low birthweight births are a subset of low birthweight births: "
            f"never more {COUNT} on the very_low_birthweight row."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {keys}, "
            f"MAX(CASE WHEN {OUTCOME} = '{LBW}' THEN {COUNT} END) AS low, "
            f"MAX(CASE WHEN {OUTCOME} = '{VLBW}' THEN {COUNT} END) AS very_low "
            f"FROM {{object}} GROUP BY {keys}) WHERE very_low > low"
        ),
        "mustBe": 0,
    }
    shared = bp.quality_checks(
        SETTING, proof.max_gap_births, missing=f["missing"], race=f["race_mask"]
    )
    return [*shared, vlbw_check]


def outcome_non_additive() -> dict:
    return {
        "column": OUTCOME,
        "reason": (
            "The outcomes overlap: every very low birthweight birth is also a "
            "low birthweight birth and many preterm births are low birthweight, "
            f"so {COUNT} summed across outcomes counts the same births two or "
            f"three times; {BIRTHS} is every birth of the place and group, "
            "repeated on every outcome row."
        ),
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
            f"{bh.SOURCE} (low and very low birthweight and premature births and "
            "their percents; birth certificates)"
        ),
        source_url=bh.SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations_text(f, proof),
        usage=usage_text(f),
        quality_checks=quality_checks(proof, f),
        # OASIS withholds percents (never counts): NULL means withheld or
        # undefined; a 0 count is OASIS's own zero (its null cell).
        suppressed_to_null=True,
        zero_is_real=True,
        pooled_min_count=rt.pooled_min_count("births with the outcome", "percents"),
        non_additive=[outcome_non_additive()],
        search_aliases={
            "en": [
                "low birth weight",
                "preterm births",
                "premature babies",
                "preemies",
                "very low birthweight",
                "pregnancy outcomes",
                "maternal health",
                "infant health",
                "medicaid births",
            ],
            "es": [
                "bajo peso al nacer",
                "nacimientos prematuros",
                "bebés prematuros",
                "bebés pequeños",
                "parto prematuro",
                "resultados del embarazo",
                "salud materna",
                "salud infantil",
                "nacimientos con medicaid",
            ],
        },
    )


# =============================================================================
# 7. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    years = bh.check_bronze_years(EXPECTED_YEARS)
    manifest.add_note("mother_age_list", bh.check_page_mother_ages())
    manifest.add_note("payer_list", bp.check_page_payers())
    gold, codes, proof = bp.build_gold(SETTING, years, manifest)
    # The §4b mask (no percent without births, decision 6) ran per year and is
    # on the manifest. The pins hold OASIS's figures, so they are checked
    # before our 20%-missing mask (Shane, 2026-10-29, decision 4).
    bp.assert_pins(gold, PINS, SETTING)
    check_no_births(gold, manifest)
    # Decision 3 (the births topic's race mask), then decision 4.
    gold, race = bp.mask_unknown_race(gold, SETTING, manifest)
    gold, missing = bp.mask_missing_share(gold, SETTING, manifest)
    f = facts(gold, manifest, proof) | {"missing": missing, "race_mask": race}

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
            OUTCOME,
        ],
    )

    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    bh.export_by_year(gold, GOLD_DIR, SETTING.layout, years)
    manifest.write(GOLD_DIR)

    emit_contract(f, codes, proof)

    rows = gold.height
    del gold
    gc.collect()
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {rows:,} rows")


if __name__ == "__main__":
    main()

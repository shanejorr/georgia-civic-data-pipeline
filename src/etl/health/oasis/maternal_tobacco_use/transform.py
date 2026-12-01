"""Transform OASIS Births into maternal_tobacco_use.

Births to Georgia-resident mothers who reported using tobacco during
pregnancy, by the mother's county of residence, Georgia and its 159
counties, 2000-2025: OASIS's percent of the group's births of known tobacco
status whose mother reported use (key metric), the births with reported use
and all births; overall, by the mother's race and ethnicity (platform race
groups), by the mother's age and by the payer for the delivery, never
crossed.

Bronze: the shared directory ``data/bronze/health/oasis/dtt_birth`` (the
Births module's GetData responses; this topic reads the ``none``,
``race-eth``, ``mage``, ``payer`` and ``ses`` requests, one response each a
year). This topic's ``bronze:`` field in ``topic-status.yaml`` resolves to it
through the ``&id007`` anchor on ``breastfeeding``. No population is read.
Reading, the summary cross-checks, the one-way race and mother's-age rows,
the race residual and the race recording break are the births helper
``src/etl/health/oasis/_births.py``; the payer rows, the percent proof, the
no-births mask, the shared columns, checks and prose are the births percent
helper ``src/etl/health/oasis/_birth_pct.py`` (``birth_outcomes`` is its
worked example). This file supplies the measure, its inexact years, pins,
facts, prose and the overrides listed under decision 11.

Measure-family verdict (§2a; the bronze report's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 4, "tobacco use in pregnancy"): one
OASIS count + percent pair of one event, a live birth whose mother reported
tobacco use, with the place's and group's births beside it. One measure, so
no category column (``category_col=None``). OASIS's measures: "Births to
Mothers that Used Tobacco During Pregnancy" and "Percent Births to Mothers
that Used Tobacco During Pregnancy" (page labels "Births Reported Tobacco
Use" / "Percent Births Reported Tobacco Use"). OASIS's definition
(DefBirth.html, fetched 2026-10-29): "The number of births to women who
reported using Tobacco during pregnancy per 100 live births. Formula =
[Number of Births to Women who reported using Tobacco during Pregnancy /
Total Number of Live Births] x 100. Records with unknown values for this
selected measure are excluded from the denominator."

Key metric (§4c): ``pct_births_tobacco_use`` (``proportion``), OASIS's
percent / 100. No ``metric_component`` and no ``pooled_rates`` (decision 3).

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (pinned:
   ``_births.EXPECTED_YEARS``), with the 2008 certificate break caveated and
   pinned (decision 7), not cut: the step (7.05% -> 6.32%) is small beside
   the decline from 8.35% (2000) to 1.30% (2025). Serving only 2008 on is a
   judgment item.
2. **Rows.** Georgia and its 159 counties x one-way breakdowns:
   ``demographic`` (``all``, seven race groups, ``race_unknown``),
   ``mother_age`` (nine groups) and ``payer`` (seven payers), each total
   once, payers from 2008 only (decision 5c, below): 160 x 18-25 =
   2,880-4,000 rows a year, 90,080 in all. ``race_unknown`` is
   all minus the seven race groups for both counts, with no percent
   (``_birth_pct`` decision 5).
3. **The percent's denominator is the group's births of known tobacco
   status, which OASIS does not publish.** Proved on every row of every
   breakdown (SES included) by the helper: the implied denominator (count x
   100 / percent) is births minus a whole number of births, at most births;
   it equals births exactly only in 2009 (``EXACT_YEAR``), so every other
   year is in ``inexact_years``. Georgia leaves out 160-2,559 births a year
   (``GEORGIA_LEFT_OUT``, 0.12%-1.92% of its births); counties far more:
   20%-61% of the births in 40 county-years with 100+ births (``WIDE_GAP``,
   decision 9). So ``num_births`` is NOT the percent's denominator, and
   neither count is tagged as a ``metric_component`` (``components=False``,
   ``numerator=False``, ``denominator=False``): the percent is served with
   the count and births beside it, untagged. A count tagged numerator alone
   (§4c's "only the components the source publishes") would be true; it is
   left untagged so that no consumer pairs it with ``num_births`` (a
   judgment item). No ``pooled_rates`` either (the denominator is not
   published). Pooling, said
   in ``usage``: SUM(count) / SUM(births) over rows with a published count is
   the share of ALL births with reported use, counting unknown status as no
   use, so it sits below OASIS's percent; where our masks NULL a count its
   num_births stays, so a pool over every row would count those births as no
   use too (data-review-claude Fix 3, 2026-10-30 round 2: 2019's counties
   pooled give 3.91% over every row, 4.07% over rows with a count); never
   average percents.
4. **Payer and SES percents are valid** (each group's own births of known
   status, decision 3), unlike OASIS's payer and SES *rates*. **Payer is a
   one-way categorical** (as ``birth_outcomes``); the payer is recorded only
   from 2008 (``_birth_pct.PAYER_ERAS``, checked on gold), said inside Data
   Talk's cut. SES rows stay in bronze (no SES demographic category yet).
5. **Withheld percents.** OASIS codes the percent ``-5`` exactly on 1-4
   births with reported use (NULL); no other code appears and no count is
   ever coded (the helper stops otherwise). ``null`` is zero.
6. **No births, no percent** (our mask, §4b, the helper's decision 4): where
   a group had no births in the place OASIS shows a percent of 0; NULL,
   counted per year on the manifest.
7. **The birth certificate break, 2008.** Georgia adopted the revised (2003)
   U.S. standard certificate in mid-2007 (2008 its first full year, as for
   the payer, ``_birth_pct.PAYERS_FROM``). The 1989 certificate asked yes or
   no to tobacco use during pregnancy; the 2003 one asks cigarettes smoked in
   the three months before pregnancy and in each trimester, and NCHS treats
   the two as not comparable (NCHS Data Brief 305; NJ DOH's "Tobacco Use
   During Pregnancy" note). Georgia's percent: 7.40% (2006), 7.05% (2007),
   6.32% (2008), 6.51% (2009) (``CERTIFICATE_BREAK``, pinned); births of
   unknown status fall from 1.50% to 0.21% of Georgia's births. Caveated
   inside Data Talk's cut ("compare from 2008"); not masked.
8. **The 2007-2008 race recording break** (``_births``' prose and pins: the
   same births as every births topic) is caveated, not masked.
9. **Counties with many births of unknown status** (``WIDE_GAP``, checked
   every run: the county-years with 100+ births where 20% or more of births
   have unknown status are exactly the pinned set): Catoosa, Dade and Walker
   (Tennessee border) 2000-2007 and 2012, Hart (South Carolina border)
   2000-2003, Charlton (Florida border) 2000-2003 and 2006-2007, and
   McDuffie, Richmond and Columbia (Augusta) 2019. There OASIS's percent
   divides by as few as 39% of births (Catoosa 2004: 496 of 808 births of
   unknown status; 26.3% against 82 / 808 = 10.1%). **There the percent
   runs high** (data-review-claude Fix 1): on the same certificate, births of
   unknown status jump in 2012 (Catoosa, Dade, Walker) and 2019 (McDuffie,
   Richmond, Columbia) while the births with reported use hold, so OASIS's
   percent is 1.2-1.7 times the mean of the years either side while count /
   births stays close to them (``SPIKES``, pinned; ``spike_facts`` checks
   it). So births of unknown status there are mostly births with no reported
   use (our reading), and count / births is probably the closer figure.
   Caveated inside Data Talk's cut and pinned; masked since 2026-10-29
   (decision 4, below: every row over 20% unknown, these 40 county totals
   among them). Before that (a judgment item:
   OASIS itself withholds other measures of this page, code -4, where over
   20% of records are missing). Why (out-of-state hospitals before 2008, a
   reporting gap in 2019) is our reading.
10. **A 0% may be 0 of 0.** OASIS shows 0 where it has no births to divide
    by (decision 6), so a group whose births all had unknown status probably
    shows 0% too (our reading); it cannot be told from no reported use
    unless OASIS's other rows bound it. No row is provably 0 of 0 (no
    breakdown's bound is 0), but since the orchestrator's decision 4
    extension (2026-10-30, data-review-claude Fix 4) the bound masks the 0%
    and withheld rows it proves over 20% unknown (Georgia's 2016 unknown
    payer among them); the rest are caveated in ``limitations``.
11. **Helper overrides** (the helper is shared; nothing in it is edited):
    ``bp.percent_column``'s ``description`` (it says "{count} / {births}",
    false here) and ``bp.births_column``'s ``description`` (it says "the
    percent's denominator") are replaced; ``bp.payer_column``'s "divides by
    that payer's own births" gains "of known tobacco status"; the
    ``percent_is_count_over_births`` check keeps its query and gets a
    description naming 2009 instead of 25 listed years;
    ``bp.inexact_sentence`` ("slightly above ... by at most X points"),
    ``bp.PERCENT_SENTENCE`` and ``bp.SES_SENTENCE`` are replaced by this
    topic's own prose, with figures read from the data and checked every run.
    The helper's race_unknown wording (``bp.RACE_SENTENCE``, the percent's
    ``null_meaning``) is this topic's data-review-claude Fix 4, folded into the
    helper at its second pass: outside ``_births.UNKNOWN_RACE_YEARS``
    race_unknown is exactly OASIS's unknown-ethnicity cell, which has a
    percent, so "OASIS publishes none" was untrue.
12. **Pinned figures** (``PINS``, ``GEORGIA_LEFT_OUT``, ``WIDE_GAP``,
    ``CERTIFICATE_BREAK``): Georgia's 2025 percent (1.30%, 1,622 of 125,143
    births) and Fulton's (0.45%, 49 of 10,932), the race and payer figures
    the description quotes, the certificate-break years, Catoosa 2004 and the
    Augusta-area 2019 rows. A re-pull that moves one stops the run.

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
Here it NULLs the 42 county totals among its rows, plus the extension's
bounded 0% and withheld rows (counted on the manifest).

**The round-2 reviews (2026-10-30)**, data-review-claude Fixes 1-3: the
county race break quotes Tift's masked 2011 figures as OASIS's and ends
with ``_births.RACE_MASKED_NOTE`` (every births topic's default now); the
add-up checks gain their bounded form (``_birth_pct._partition_bounded``,
``_counties_bounded``: the total minus the published parts between 0 and
the NULL parts' births); and the pooled ratio of ``usage`` and the
``num_births`` description is qualified to rows with a published count.

**Decision 3, the race mask** (the orchestrator's scope ruling of
2026-10-30; the births topic's share, ``_birth_pct.mask_unknown_race``):
race groups' percent, count and ``num_births`` are NULL where over 20% of a
county-year's births have unknown race (2000-2012), so ``num_births`` equals
the births topic's, NULLs included (data-review-claude Fix 2 and Judgment
Call 1). Applied after the pins, before the 20%-missing mask. The counts'
NULLs are pinned to the masks' tallies (Fix 3); the add-up sentences say
where the masks break the sums and the quoted shares are the served gold's
(Fix 1); the served check descriptions name no internal decision (Fix 5).

§4b masks: decision 6 and the 20%-missing mask. Percents above 1 cannot occur (count <=
births
is checked); counts are whole and >= 0. Extreme-but-conceivable percents
(a small group's, named in limitations from ``highest_facts``) are preserved as
published.

Quality checks authored (§15b): the helper's (the percent exact in 2009 and,
in every other year, at least count / births with its denominator within the
widest gap of births; withheld on 1-4 and published otherwise; no percent
without births; race_unknown without one; count <= births; one breakdown per
row; race groups, mother's ages and payers add to all and counties to Georgia
for both counts; payer eras; the full grid; tract_geoid NULL; year >= 2000),
plus the percent 0 exactly where the count is 0.

Usage:
    uv run python -m src.etl.health.oasis.maternal_tobacco_use.transform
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

TOPIC = "maternal_tobacco_use"
BRONZE_DIR = bh.BIRTH_DIR
GOLD_DIR = Path("data/gold/health/maternal_tobacco_use")

EXPECTED_YEARS = bh.EXPECTED_YEARS
YEARS_TEXT = bh.YEARS_TEXT

TOBACCO = "tobacco_use"
# Decision 3: the one year OASIS's denominator is every birth (proved; every
# other year leaves births of unknown tobacco status out).
EXACT_YEAR = 2009
# Decision 7: the revised (2003) certificate's first full year in Georgia.
CERTIFICATE_FROM = bp.PAYERS_FROM

SETTING = bp.BirthPctTopic(
    measures=(
        bp.PercentMeasure(
            TOBACCO,
            "Births to Mothers that Used Tobacco During Pregnancy",
            "Percent Births to Mothers that Used Tobacco During Pregnancy",
            "tobacco use during pregnancy",
            inexact_years=tuple(y for y in EXPECTED_YEARS if y != EXACT_YEAR),
        ),
    ),
    category_col=None,
    pct_col="pct_births_tobacco_use",
    count_col="num_births_tobacco_use",
    payer=True,
    known_status="tobacco status",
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

FULTON = "13121"
CATOOSA = "13047"
pin = bp.state_pin

# Probe figures: Georgia's 2025 percent and Fulton's (the percent rounded to 4
# decimals: Georgia's 0.012987 is 0.0130).
GEORGIA_2025 = pin(2025, **{KEY_METRIC: 0.0130, COUNT: 1_622, BIRTHS: 125_143})
FULTON_2025 = bp.county_pin(
    FULTON, 2025, **{KEY_METRIC: 0.0045, COUNT: 49, BIRTHS: 10_932}
)
GEORGIA_2000 = pin(2000, **{KEY_METRIC: 0.0835, COUNT: 10_861, BIRTHS: 132_286})
# The race and payer gaps the description quotes (2025).
WHITE_2025 = pin(2025, demographic="white", **{KEY_METRIC: 0.0205, COUNT: 1_105})
BLACK_2025 = pin(2025, demographic="black", **{KEY_METRIC: 0.0108, COUNT: 407})
HISPANIC_2025 = pin(2025, demographic="hispanic", **{KEY_METRIC: 0.0021, COUNT: 49})
MEDICAID_2025 = pin(2025, payer="medicaid", **{KEY_METRIC: 0.0243, COUNT: 1_210})
PRIVATE_2025 = pin(2025, payer="private_insurance", **{KEY_METRIC: 0.0046, COUNT: 262})
# Decision 9: the widest county gap (Catoosa 2004) and the Augusta-area 2019
# rows (Richmond, Columbia).
CATOOSA_2004 = bp.county_pin(
    CATOOSA, 2004, **{KEY_METRIC: 0.2628, COUNT: 82, BIRTHS: 808}
)
CATOOSA_2004_UNKNOWN = 496  # births of unknown status (our calculation)
PINS: list[dict] = [
    GEORGIA_2025,
    FULTON_2025,
    GEORGIA_2000,
    WHITE_2025,
    BLACK_2025,
    HISPANIC_2025,
    MEDICAID_2025,
    PRIVATE_2025,
    CATOOSA_2004,
    *bh.RACE_BREAK_PINS,
]
# Decision 9 (data-review-claude Fix 1): the same-certificate spikes of births
# of unknown status, 2012 on the Tennessee border and 2019 in the Augusta
# area, with the years either side: (county, year) -> (percent, births with
# reported use, births). ``spike_facts`` checks the percent jumps there while
# count / births holds.
SPIKE_YEAR = {
    "13047": 2012,  # Catoosa
    "13083": 2012,  # Dade
    "13295": 2012,  # Walker
    "13189": 2019,  # McDuffie
    "13245": 2019,  # Richmond
    "13073": 2019,  # Columbia
}
SPIKES: dict[tuple[str, int], tuple[float, int, int]] = {
    ("13047", 2011): (0.1881, 123, 741),
    ("13047", 2012): (0.3172, 138, 780),
    ("13047", 2013): (0.1829, 135, 743),
    ("13083", 2011): (0.2303, 35, 178),
    ("13083", 2012): (0.3889, 42, 179),
    ("13083", 2013): (0.2363, 43, 184),
    ("13295", 2011): (0.2431, 167, 739),
    ("13295", 2012): (0.3280, 163, 736),
    ("13295", 2013): (0.2483, 181, 735),
    ("13189", 2018): (0.0614, 17, 283),
    ("13189", 2019): (0.0638, 12, 280),
    ("13189", 2020): (0.0415, 11, 267),
    ("13245", 2018): (0.0338, 94, 2_828),
    ("13245", 2019): (0.0405, 87, 2_837),
    ("13245", 2020): (0.0275, 73, 2_691),
    ("13073", 2018): (0.0200, 37, 1_867),
    ("13073", 2019): (0.0224, 30, 1_767),
    ("13073", 2020): (0.0168, 30, 1_794),
}
PINS += [
    bp.county_pin(fips, year, **{KEY_METRIC: p, COUNT: n, BIRTHS: b})
    for (fips, year), (p, n, b) in SPIKES.items()
]
# The percent's jump over the mean of the years either side is at least
# SPIKE_MIN_JUMP, while count / births stays within SPIKE_SHARE_BAND of theirs.
SPIKE_MIN_JUMP = 1.2
SPIKE_SHARE_BAND = (0.8, 1.2)
# Decision 7: Georgia's percent across the 2008 certificate break.
CERTIFICATE_BREAK = {2006: 0.0740, 2007: 0.0705, 2008: 0.0632, 2009: 0.0651}
PINS += [pin(y, **{KEY_METRIC: v}) for y, v in CERTIFICATE_BREAK.items()]

# Decision 3: Georgia's births OASIS's denominator leaves out (its total row;
# births minus count x 100 / percent), every year.
GEORGIA_LEFT_OUT: dict[int, int] = {
    2000: 2_170,
    2001: 2_559,
    2002: 2_171,
    2003: 2_004,
    2004: 2_125,
    2005: 1_115,
    2006: 2_228,
    2007: 2_264,
    2008: 311,
    2009: 0,
    2010: 185,
    2011: 357,
    2012: 997,
    2013: 160,
    2014: 1_665,
    2015: 1_095,
    2016: 833,
    2017: 291,
    2018: 321,
    2019: 1_652,
    2020: 242,
    2021: 332,
    2022: 299,
    2023: 328,
    2024: 302,
    2025: 253,
}

# Decision 9: county-years (100+ births, a percent above 0) where at least
# WIDE_SHARE of births have unknown tobacco status, in prose order. The set
# is checked every run.
WIDE_SHARE = 0.20
WIDE_MIN_BIRTHS = 100
_BORDER_YEARS = (*range(2000, 2008), 2012)
WIDE_GAP: dict[str, tuple[int, ...]] = {
    "13047": _BORDER_YEARS,  # Catoosa (Tennessee border)
    "13083": _BORDER_YEARS,  # Dade
    "13295": _BORDER_YEARS,  # Walker
    "13147": (2000, 2001, 2002, 2003),  # Hart (South Carolina border)
    "13049": (2000, 2001, 2002, 2003, 2006, 2007),  # Charlton (Florida border)
    "13189": (2019,),  # McDuffie (Augusta area)
    "13245": (2019,),  # Richmond
    "13073": (2019,),  # Columbia
}

# =============================================================================
# 4. Facts quoted in the prose
# =============================================================================


def _totals(gold: pl.DataFrame) -> pl.DataFrame:
    return gold.filter(
        (pl.col("demographic") == "all")
        & (pl.col(bh.MOTHER_AGE_COL) == "all")
        & (pl.col(bp.PAYER_COL) == "all")
    )


def county_names() -> dict[str, str]:
    """FIPS -> county name (the Births page's geographies, checked against
    the counties dimension)."""
    return {fips: name for name, fips in bh.county_fips_map().items()}


def check_georgia_left_out(proof: bp.ProofTally) -> None:
    """Decision 3: Georgia's births left out of OASIS's denominator are the
    pinned figures in every year (0 in 2009 only)."""
    seen = {int(y): n for y, n in proof.georgia_gap[TOBACCO].items()}
    if seen != GEORGIA_LEFT_OUT:
        raise ValueError(
            f"Georgia's births left out of the denominator are {seen}, "
            f"documented {GEORGIA_LEFT_OUT}; update the prose."
        )
    # The quality check's bound names Georgia's widest year as the widest gap.
    if proof.max_gap_births[TOBACCO] != max(GEORGIA_LEFT_OUT.values()):
        raise ValueError("a row leaves out more births than Georgia's widest year")


def georgia_left_out_facts(state: pl.DataFrame) -> dict:
    """Georgia's births of unknown status before and from the certificate
    break, as counts and shares of its births (``state``: Georgia's totals)."""
    births = dict(state.select("year", BIRTHS).iter_rows())
    out = {}
    for era, years in (
        ("before", [y for y in GEORGIA_LEFT_OUT if y < CERTIFICATE_FROM]),
        ("from", [y for y in GEORGIA_LEFT_OUT if y >= CERTIFICATE_FROM]),
    ):
        gaps = {y: GEORGIA_LEFT_OUT[y] for y in years if GEORGIA_LEFT_OUT[y]}
        shares = [n / births[y] for y, n in gaps.items()]
        out[era] = {
            "min": min(gaps.values()),
            "max": max(gaps.values()),
            "share_min": min(shares),
            "share_max": max(shares),
        }
    near = {
        y: GEORGIA_LEFT_OUT[y] / births[y]
        for y in (CERTIFICATE_FROM - 1, CERTIFICATE_FROM)
    }
    return {**out, "share_across_break": near}


def unknown_status(gold: pl.DataFrame) -> pl.DataFrame:
    """County totals with WIDE_MIN_BIRTHS+ births and a percent above 0: births
    of unknown status (our calculation: births minus count / percent, a whole
    number on every row, proved by the helper) and their share."""
    return (
        _totals(gold)
        .filter(
            pl.col("county_fips").is_not_null()
            & (pl.col(BIRTHS) >= WIDE_MIN_BIRTHS)
            & (pl.col(KEY_METRIC) > 0)
        )
        .with_columns(
            unknown=(pl.col(BIRTHS) - pl.col(COUNT) / pl.col(KEY_METRIC))
            .round(0)
            .cast(pl.Int64),
            points=(pl.col(KEY_METRIC) - pl.col(COUNT) / pl.col(BIRTHS)) * 100,
        )
        .with_columns(share=pl.col("unknown") / pl.col(BIRTHS))
    )


def wide_gap_facts(gold: pl.DataFrame) -> dict:
    """Decision 9's figures, checked: the flagged county-years are exactly
    WIDE_GAP, Catoosa 2004's unknown births are pinned; the share range and
    the widest point gap among them."""
    table = unknown_status(gold)
    flagged = table.filter(pl.col("share") >= WIDE_SHARE)
    seen = set(flagged.select("county_fips", "year").iter_rows())
    pinned = {(f, y) for f, years in WIDE_GAP.items() for y in years}
    if seen != pinned:
        raise ValueError(
            f"county-years with {WIDE_SHARE:.0%}+ births of unknown status "
            f"moved: new {sorted(seen - pinned)}, gone {sorted(pinned - seen)}"
        )
    catoosa = table.filter(
        (pl.col("county_fips") == CATOOSA) & (pl.col("year") == 2004)
    )
    if catoosa["unknown"].to_list() != [CATOOSA_2004_UNKNOWN]:
        raise ValueError(f"Catoosa 2004 unknown births moved: {catoosa}")
    if catoosa["share"].item() != flagged["share"].max():
        raise ValueError("Catoosa 2004 is no longer the widest county gap")
    widest = flagged.sort("points", descending=True).row(0, named=True)
    return {
        "county_years": flagged.height,
        "counties": flagged["county_fips"].n_unique(),
        "share_min": float(flagged["share"].min()),
        "share_max": float(flagged["share"].max()),
        "widest_points": {
            k: widest[k] for k in ("year", "county_fips", KEY_METRIC, COUNT, BIRTHS)
        },
    }


def spike_facts() -> dict:
    """Decision 9's evidence that the percent runs high where many births have
    unknown status (data-review-claude Fix 1; ``SPIKES`` is pinned): in each
    spike county-year the percent is at least SPIKE_MIN_JUMP times the mean of
    the years either side, while count / births stays within
    SPIKE_SHARE_BAND of theirs. Returns the jump range."""
    jumps, shares = [], []
    for fips, year in SPIKE_YEAR.items():
        p, n, b = SPIKES[(fips, year)]
        sides = [SPIKES[(fips, y)] for y in (year - 1, year + 1)]
        jumps.append(p / (sum(s[0] for s in sides) / 2))
        shares.append((n / b) / (sum(s[1] / s[2] for s in sides) / 2))
    lo, hi = SPIKE_SHARE_BAND
    if min(jumps) < SPIKE_MIN_JUMP or not all(lo <= s <= hi for s in shares):
        raise ValueError(f"the spikes moved: jumps {jumps}, count shares {shares}")
    return {"jump_min": min(jumps), "jump_max": max(jumps)}


def highest_facts(gold: pl.DataFrame, names: dict[str, str]) -> dict:
    """The highest served percent (data-review-claude Fix 3): a small group;
    its known-status births (our calculation, count / percent) may be fewer
    than its births."""
    row = gold.sort(KEY_METRIC, descending=True, nulls_last=True).row(0, named=True)
    if row[BIRTHS] >= 50:
        raise ValueError(f"the highest percent is no longer a small group's: {row}")
    known = round(row[COUNT] / row[KEY_METRIC])
    if abs(known - row[COUNT] / row[KEY_METRIC]) > 1e-6 or known > row[BIRTHS]:
        raise ValueError(f"the highest percent's known-status births moved: {row}")
    cols = ["demographic", bh.MOTHER_AGE_COL, bp.PAYER_COL]
    breakdown = [f"{c} {row[c]}" for c in cols if row[c] != "all"]
    return {
        **{k: row[k] for k in NATURAL_KEYS + METRIC_COLUMNS if k != "tract_geoid"},
        "known_status_births": known,
        "name": names.get(row["county_fips"], "Georgia"),
        "breakdown": breakdown[0] if breakdown else "all",
    }


def _no_births_check(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """The no-births mask: the manifest's cells are exactly the gold rows with
    no births that would otherwise carry OASIS's 0 (race_unknown has no
    percent at all). Returns ``bp.gap_facts`` plus the masked count."""
    masked = bp.no_births_masked(manifest, SETTING)
    gaps = bp.gap_facts(gold, SETTING)
    unmasked = gaps["no_births_rows"] - gaps["no_births_rows_by_slice"].get(
        rt.RACE_UNKNOWN, 0
    )
    if masked != unmasked:
        raise ValueError(f"no-births mask: manifest {masked}, gold {unmasked}")
    return {**gaps, "no_births_masked": masked}


def _row(row: dict, names: dict[str, str]) -> dict:
    """A gold row's quoted figures, with its county's name."""
    out = {k: row[k] for k in ("year", "county_fips", KEY_METRIC, COUNT, BIRTHS)}
    return out | {"name": names.get(row["county_fips"], "Georgia")}


def facts(
    gold: pl.DataFrame, manifest: TransformManifest, proof: bp.ProofTally
) -> dict:
    """Data-derived figures of OASIS's published values (before our
    20%-missing mask: the pins, Georgia's births of unknown status, the wide
    county gaps and spikes the mask removes), checked."""
    bp.assert_pins(gold, PINS, SETTING)
    check_georgia_left_out(proof)
    manifest.add_note("payer_recording_eras", bp.check_payer_eras(gold, SETTING))
    # Decision 10's premise: a published percent is 0 exactly where no birth
    # had reported use (also a quality check).
    published = gold.filter(pl.col(KEY_METRIC).is_not_null())
    if published.filter((pl.col(KEY_METRIC) == 0) != (pl.col(COUNT) == 0)).height:
        raise ValueError("a published percent of 0 with reported use, or vice versa")
    names = county_names()
    totals = _totals(gold)
    state = totals.filter(pl.col("county_fips").is_null()).sort("year")
    wide = wide_gap_facts(gold)
    wide["widest_points"] = _row(wide["widest_points"], names)
    return {
        **_no_births_check(gold, manifest),
        "georgia_series": {
            str(y): round(v, 4) for y, v in state.select("year", KEY_METRIC).iter_rows()
        },
        "georgia_left_out": georgia_left_out_facts(state),
        "georgia_gap_points_max": round(proof.georgia_points[TOBACCO], 4),
        "wide_gap": wide,
        "spikes": spike_facts(),
        **bp.race_break_facts(gold, SETTING),
    }


def masked_facts(
    gold: pl.DataFrame,
    manifest: TransformManifest,
    pre: dict,
    missing: dict,
    race: dict,
) -> dict:
    """The figures of the served (masked) gold: decision 4's rows, which must
    include every WIDE_GAP county-year, the highest percent and the newest
    year's county range; the whole set on the manifest."""
    names = county_names()
    totals = _totals(gold)
    left = (
        totals.filter(
            pl.col("county_fips").is_not_null() & pl.col(KEY_METRIC).is_not_null()
        )
        .select("county_fips", "year")
        .iter_rows()
    )
    kept = {(f, y) for f, y in left} & {
        (f, y) for f, years in WIDE_GAP.items() for y in years
    }
    if kept:
        raise ValueError(f"WIDE_GAP county-years not masked: {sorted(kept)}")
    newest = totals.filter(
        pl.col("county_fips").is_not_null()
        & (pl.col("year") == EXPECTED_YEARS[-1])
        & (pl.col(BIRTHS) >= 1000)
    ).sort(KEY_METRIC)
    if newest[KEY_METRIC].null_count():
        raise ValueError("a 1,000+ birth county of the newest year is masked")
    georgia_2016 = gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col("year") == 2016)
        & (pl.col(bp.PAYER_COL) == "unknown")
    )
    if georgia_2016[COUNT].to_list() != [None]:
        raise ValueError(f"Georgia's 2016 unknown payer is not masked: {georgia_2016}")
    out = {
        **pre,
        **bp.gap_facts(gold, SETTING),
        "missing": missing,
        "race_mask": race,
        "newest_county_low": _row(newest.row(0, named=True), names),
        "newest_county_high": _row(newest.row(-1, named=True), names),
        "highest_percent": highest_facts(gold, names),
    }
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Tobacco Use During Pregnancy"
DATA_TALK_CUT = 500  # characters of limitations Data Talk's narrator reads
SUMMARY = (
    "Percent of births whose mother reported using tobacco during pregnancy, "
    "by the mother's race and age and the payer, Georgia and its counties, "
    f"{YEARS_TEXT} (DPH OASIS)."
)


def _pct(x: float, places: int = 1) -> str:
    return f"{x * 100:.{places}f}%"


def _points(row: dict) -> str:
    """How far a row's percent runs above count / births, in percentage
    points (one decimal)."""
    return f"{(row[KEY_METRIC] - row[COUNT] / row[BIRTHS]) * 100:.1f}"


def _and(items: list[str]) -> str:
    """a, b and c."""
    return ", ".join(items[:-1]) + f" and {items[-1]}" if len(items) > 1 else items[0]


def _years(years: tuple[int, ...]) -> str:
    """Runs of consecutive years: 2000-2007 and 2012."""
    runs: list[list[int]] = []
    for y in sorted(years):
        if runs and y == runs[-1][-1] + 1:
            runs[-1].append(y)
        else:
            runs.append([y])
    return _and([f"{r[0]}-{r[-1]}" if len(r) > 1 else str(r[0]) for r in runs])


def wide_gap_places(names: dict[str, str]) -> str:
    """WIDE_GAP in prose: counties with the same years grouped, in order."""
    groups: dict[tuple[int, ...], list[str]] = {}
    for fips, years in WIDE_GAP.items():
        groups.setdefault(years, []).append(names[fips])
    return "; ".join(f"{_and(c)} in {_years(y)}" for y, c in groups.items())


def wide_gap_places_short(names: dict[str, str]) -> str:
    """WIDE_GAP for the cut: years before the certificate break as "before
    2008", later years named; counties with the same wording grouped."""
    groups: dict[str, list[str]] = {}
    for fips, years in WIDE_GAP.items():
        parts = []
        if any(y < CERTIFICATE_FROM for y in years):
            parts.append(f"before {CERTIFICATE_FROM}")
        later = tuple(y for y in years if y >= CERTIFICATE_FROM)
        if later:
            parts.append(f"in {_years(later)}")
        groups.setdefault(" and ".join(parts), []).append(names[fips])
    return "; ".join(f"{_and(c)} {label}" for label, c in groups.items())


def spike_example(counts: bool = True) -> str:
    """Catoosa's 2012 spike and the year before, for the cut (``counts``
    False: percents only) and usage."""
    fips = CATOOSA
    year = SPIKE_YEAR[fips]
    before, spike = SPIKES[(fips, year - 1)], SPIKES[(fips, year)]
    out = f"Catoosa {_pct(before[0])} in {year - 1}, {_pct(spike[0])} in {year}"
    if counts:
        out += f" with {spike[1]} births with use against {before[1]}"
    return out


def description_text() -> str:
    ga, ga00 = GEORGIA_2025, GEORGIA_2000
    return (
        "Births to Georgia-resident mothers who reported using tobacco during "
        "pregnancy, as recorded on the birth certificate, by the mother's county "
        f"of residence, Georgia and each of its 159 counties, {YEARS_TEXT}: "
        "overall, by the mother's race and ethnicity, by the mother's age and by "
        "the payer for the delivery (never crossed), from Georgia DPH's OASIS. "
        "Key metric: OASIS's percent of the group's births of known tobacco "
        "status whose mother reported use, as a proportion, with the births with "
        "reported use and all births beside it (all births are not the "
        f"percent's denominator). Georgia {ga['year']}: "
        f"{_pct(ga[KEY_METRIC], 2)} ({ga[COUNT]:,} births; "
        f"{_pct(ga00[KEY_METRIC], 2)} in {ga00['year']}); "
        f"{_pct(WHITE_2025[KEY_METRIC])} for white mothers, "
        f"{_pct(BLACK_2025[KEY_METRIC])} for black and "
        f"{_pct(HISPANIC_2025[KEY_METRIC])} for Hispanic mothers; "
        f"{_pct(MEDICAID_2025[KEY_METRIC])} of Medicaid-paid births and "
        f"{_pct(PRIVATE_2025[KEY_METRIC])} of privately insured ones. Use it for "
        "smoking in pregnancy by county, race, mother's age or payer and over "
        f"time (from {CERTIFICATE_FROM} for one certificate question). The "
        "births topic counts the same births (its num_births equals this "
        "topic's, NULLs included); birth outcomes, prenatal care and "
        "breastfeeding are other topics."
    )


def cut_text(f: dict, names: dict[str, str]) -> str:
    """The sentences Data Talk's narrator reads (a 500-character cut): what
    the percent is, the certificate break, the race and payer comparability
    years and the counties with many births of unknown status."""
    w = f["wide_gap"]
    return (
        "OASIS's percent of births to mothers who reported tobacco use in "
        "pregnancy, out of births of known status (unpublished), not all births. "
        f"The certificate changed in mid-{CERTIFICATE_FROM - 1}: compare from "
        f"{CERTIFICATE_FROM} (payer rows start then), race groups from "
        f"{bh.RACE_SETTLED_FROM} (Georgia) or {bh.RACE_COUNTY_SETTLED_FROM} "
        "(counties). Percent and count are NULL where over 20% of a row's births "
        f"have unknown status, as in {wide_gap_places_short(names)} (up to "
        f"{w['share_max']:.0%}; our mask)."
    )


def inexact_text(f: dict, proof: bp.ProofTally, names: dict[str, str]) -> str:
    """Decision 3 in prose (replaces ``bp.inexact_sentence``, which says
    "in some years ... slightly above", false here)."""
    g, w = f["georgia_left_out"], f["wide_gap"]
    pre, post = g["before"], g["from"]
    widest = w["widest_points"]
    catoosa = CATOOSA_2004
    return (
        "OASIS leaves births of unknown tobacco status out of the percent's "
        f"denominator in every year but {EXACT_YEAR} (proved on every row: in "
        f"{EXACT_YEAR} the percent equals {COUNT} / {BIRTHS} exactly) and "
        "publishes no count of them. By our calculation (births minus count / "
        f"percent) Georgia left out {pre['min']:,}-{pre['max']:,} births a year "
        f"in 2000-{CERTIFICATE_FROM - 1} ({pre['share_min']:.2%}-"
        f"{pre['share_max']:.2%} of its births) and {post['min']:,}-"
        f"{post['max']:,} from {CERTIFICATE_FROM} ({post['share_min']:.2%}-"
        f"{post['share_max']:.2%}), so Georgia's percent runs at most "
        f"{f['georgia_gap_points_max']:.2f} percentage points above {COUNT} / "
        f"{BIRTHS}. In counties the gap was wide: in {w['county_years']} "
        f"county-years with {WIDE_MIN_BIRTHS}+ births ({w['counties']} counties) "
        f"{w['share_min']:.0%}-{w['share_max']:.0%} of births have unknown "
        f"status ({wide_gap_places(names)}), and their percents and counts are "
        "NULL here (our 20% mask, below). In Catoosa in "
        f"{catoosa['year']}, {CATOOSA_2004_UNKNOWN} of {catoosa[BIRTHS]} births "
        f"had unknown status, and OASIS's {_pct(catoosa[KEY_METRIC])} compares "
        f"with {catoosa[COUNT]} / {catoosa[BIRTHS]} = "
        f"{_pct(catoosa[COUNT] / catoosa[BIRTHS])}; OASIS's percent there ran up "
        f"to {_points(widest)} points above the counts' ratio ({widest['name']} "
        f"{widest['year']}). {spike_text(f, names)} Our "
        "reading: records of births in out-of-state hospitals (the Tennessee, "
        f"South Carolina and Florida borders) before {CERTIFICATE_FROM} and, on "
        "the Tennessee border, again in 2012, and a reporting gap in the Augusta "
        "area in 2019."
    )


def spike_text(f: dict, names: dict[str, str]) -> str:
    """Decision 9: there the percent runs high, not just loose (data-review-
    claude Fix 1; figures from the pinned ``SPIKES``, checked by
    ``spike_facts``)."""
    s = f["spikes"]
    groups: dict[int, list[str]] = {}
    for fips, year in SPIKE_YEAR.items():
        groups.setdefault(year, []).append(names[fips])
    where = " and ".join(f"{y} ({', '.join(c)})" for y, c in groups.items())
    fips = CATOOSA
    year = SPIKE_YEAR[fips]
    rows = [SPIKES[(fips, y)] for y in (year - 1, year, year + 1)]
    return (
        "There OASIS's percent ran high, not just loose: on the same certificate, "
        f"births of unknown status jump in {where} while the births with reported "
        f"use hold, so OASIS's percent is {s['jump_min']:.1f}-{s['jump_max']:.1f} "
        "times the mean of the years either side while count / births stays close "
        f"to theirs (Catoosa: {_and([_pct(r[0]) for r in rows])} in "
        f"{year - 1}-{year + 1}, with {_and([str(r[1]) for r in rows])} births "
        "with reported use). So births of unknown status there are mostly births "
        "with no reported use (our reading), which is why those rows are masked "
        "rather than served."
    )


def certificate_text(f: dict) -> str:
    """Decision 7 in prose."""
    cb, near = CERTIFICATE_BREAK, f["georgia_left_out"]["share_across_break"]
    before, after = CERTIFICATE_FROM - 1, CERTIFICATE_FROM
    return (
        "The certificate break: Georgia adopted the revised (2003) U.S. standard "
        f"birth certificate in mid-{before} ({after} is its first full year, as "
        "for the payer). The 1989 certificate asked whether the mother used "
        "tobacco during pregnancy; the 2003 one asks the cigarettes smoked in the "
        "three months before pregnancy and in each trimester, and NCHS treats "
        "the two as not comparable. Georgia's percent steps from "
        f"{_pct(cb[before - 1], 2)} in {before - 1} and {_pct(cb[before], 2)} in "
        f"{before} to {_pct(cb[after], 2)} in {after} ({_pct(cb[after + 1], 2)} in "
        f"{after + 1}), and births of unknown status fall from "
        f"{near[before]:.2%} to {near[after]:.2%} of Georgia's births. OASIS does "
        "not document how it maps the new item to tobacco use (our reading: "
        "smoking in any trimester, as NCHS counts it). The step is small beside "
        f"the decline from {_pct(GEORGIA_2000[KEY_METRIC], 2)} in "
        f"{GEORGIA_2000['year']} to {_pct(GEORGIA_2025[KEY_METRIC], 2)} in "
        f"{GEORGIA_2025['year']}, so every year is served; compare levels from "
        f"{after}."
    )


def zero_sentence(f: dict) -> str:
    """Decision 10 with the decision 4 extension (data-review-claude Fix 4)."""
    m = f["missing"]
    return (
        "OASIS shows 0 where it has no births to divide by, so a group whose "
        "births all had unknown status probably shows 0% too (our reading): "
        "such a 0 cannot be told apart from no reported use unless OASIS's "
        "other rows bound the group's births of known status. Where they prove "
        "over 20% of its births unknown, the percent and count are NULL (the "
        f"20% mask above: {m['bounded_zero_rows']:,} 0% and "
        f"{m['bounded_withheld_rows']:,} withheld rows, Georgia's unknown payer "
        "of 2016 among them); no 0% is provably 0 of 0. The other 0s are served "
        "as published, most likely in small groups of the counties above."
    )


SES_SENTENCE = (
    "Not served: OASIS's SES-vulnerability rows (their percents are valid, each "
    "dividing by the SES group's own births of known status, but the platform "
    "has no SES group yet) and the mother's education."
)


def limitations_text(f: dict, proof: bp.ProofTally) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    names = county_names()
    cut = cut_text(f, names)
    # Data Talk keeps the start up to the last full stop before character
    # DATA_TALK_CUT (``answerer._truncate_at_sentence``): the cut sentences
    # must end before it.
    if len(cut) > DATA_TALK_CUT:
        raise ValueError(f"the cut sentences are {len(cut)} characters; shorten")
    withheld = f["rows_with_births_withheld"] / f["rows_with_births"]
    high, low = f["newest_county_high"], f["newest_county_low"]
    top = f["highest_percent"]
    return (
        f"{cut} {bh.SCOPE_SENTENCE} {bp.percent_sentence(SETTING)} "
        f"{bp.one_way_sentence(SETTING)} {bp.SUPPRESSION_SENTENCE} "
        f"{withheld:.0%} of rows with births have no percent (withheld on 1-4 "
        "births with reported use, or NULLed by our masks), mostly small "
        f"counties and groups. {bp.NO_BIRTHS_SENTENCE} That covers "
        f"{f['no_births_masked']:,} rows, mostly small race and age groups and "
        f"payers. {inexact_text(f, proof, names)} "
        f"{bp.missing_sentence(f['missing'])} {zero_sentence(f)} "
        f"{certificate_text(f)} {bh.race_break_prose(f)} "
        f"{bp.race_mask_sentence(f['race_mask'])} {bp.RACE_SENTENCE} "
        f"{bp.mother_age_sentence(f['missing'])} "
        f"{bp.PAYER_ERA_SENTENCE} Small groups give extreme percents, preserved "
        f"as published: the highest, {top[KEY_METRIC]:.0%} ({top['name']} "
        f"{top['year']}, {top['breakdown']}), is {top[COUNT]} of the "
        f"{top['known_status_births']} births of known status among "
        f"{top[BIRTHS]} births. In "
        f"{EXPECTED_YEARS[-1]}, counties with 1,000+ births range "
        f"from {_pct(low[KEY_METRIC], 2)} ({low['name']}) to "
        f"{_pct(high[KEY_METRIC], 2)} ({high['name']}). {EXPECTED_YEARS[-1]}, the "
        f"newest year, was added to OASIS on {bh.NEWEST_YEAR_ADDED}; OASIS marks "
        "no year provisional. "
        f"{bp.add_up_sentence(SETTING, f['missing'], f['race_mask'])} "
        f"{SES_SENTENCE} tract_geoid is always NULL."
    )


def usage_text(f: dict, names: dict[str, str]) -> str:
    """How to query and combine (data-review-claude Fixes 1-2: the widest
    county gap quoted from the facts; where many births have unknown status,
    count / births is probably the closer figure)."""
    return (
        "Pin demographic = 'all', mother_age = 'all' and payer = 'all' for "
        "totals; the three breakdowns are never crossed, so filter one and leave "
        f"the others at 'all'. Compare places, groups or years with {KEY_METRIC}. "
        "OASIS's denominator (births of known tobacco status) is not published, "
        f"so the percent does not pool: SUM({COUNT}) / SUM({BIRTHS}) over rows "
        f"with a published {COUNT} is a different figure, the share of all "
        "births with reported use, counting unknown status as no use, below "
        f"OASIS's percent (where our masks NULL a count, leave its {BIRTHS} out "
        "too, or those births count as no use); never average "
        f"percents. Compare years from {CERTIFICATE_FROM} (the certificate "
        f"changed), race groups from {bh.RACE_SETTLED_FROM} (Georgia) or "
        f"{bh.RACE_COUNTY_SETTLED_FROM} (counties); payer rows start in "
        f"{bp.PAYERS_FROM}. Where over 20% of a row's births have unknown status "
        f"({wide_gap_places_short(names)}, among others) {KEY_METRIC} and "
        f"{COUNT} are NULL (our mask; OASIS's percent ran high there: "
        f"{spike_example()}), {BIRTHS} kept. Read directly with DuckDB over "
        "Parquet."
    )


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
        payer_column(f),
        percent_column(f, codes),
        bp.count_column(
            SETTING,
            "Live births to mothers resident in the place, in the group, whose "
            "mother reported using tobacco during pregnancy on the birth "
            "certificate (OASIS's Births to Mothers that Used Tobacco During "
            "Pregnancy).",
            numerator=False,
        )
        | {
            "label": "Births With Reported Tobacco Use",
            "null_meaning": bp.count_null_meaning(f["missing"], f["race_mask"]),
        },
        births_column(f),
    ]


def _replace(text: str, old: str, new: str) -> str:
    """Replace ``old`` once, stopping if the helper's wording moved."""
    if text.count(old) != 1:
        raise ValueError(f"helper wording moved: {old!r} not found once")
    return text.replace(old, new)


def payer_column(f: dict) -> dict:
    """``bp.payer_column`` in known-status mode ("of known tobacco status")."""
    return bp.payer_column(SETTING, f["missing"])


def percent_column(f: dict, codes: dict[str, int]) -> dict:
    """``bp.percent_column`` with this topic's description (decision 11: the
    helper's says the percent is count / births)."""
    ga, cat = GEORGIA_2025, CATOOSA_2004
    col = bp.percent_column(
        SETTING,
        label="Percent of Births, Tobacco Use",
        short="Share of births (known status) with reported tobacco use",
        what="whose mother reported tobacco use",
        codes=codes,
        masked=f["no_births_masked"],
        components=False,
        example="",
    )
    col["null_meaning"] = col["null_meaning"].replace(
        bp.RACE_UNKNOWN_NO_PERCENT,
        f"{bp.missing_null_meaning(f['missing'], clause=True)}"
        f"{bp.race_mask_null_meaning(f['race_mask'])} {bp.RACE_UNKNOWN_NO_PERCENT}",
    )
    col["description"] = (
        "OASIS's percent of the group's live births whose mother reported using "
        "tobacco during pregnancy, as a proportion (OASIS's percent / 100). "
        "OASIS's denominator is the group's births of known tobacco status "
        "(births of unknown status are left out, its definition), which OASIS "
        f"does not publish, so the percent equals {COUNT} / {BIRTHS} only in "
        f"{EXACT_YEAR} (proved on every row) and runs above that ratio in every "
        f"other year: by at most {f['georgia_gap_points_max']:.2f} percentage "
        "points for Georgia. Where over 20% of a row's births have unknown "
        "status (OASIS's percent ran far above the ratio and high there: "
        f"Catoosa {cat['year']}, {_pct(cat[KEY_METRIC])} against {cat[COUNT]} / "
        f"{cat[BIRTHS]} = {_pct(cat[COUNT] / cat[BIRTHS])}; {spike_example()}), "
        "the percent and count are NULL (our mask, limitations). A mother's age "
        "group, race group or payer divides by "
        "its own births of known status. Never average percents across rows; "
        f"SUM({COUNT}) / SUM({BIRTHS}) is a different, lower figure (usage). "
        f"The certificate's question changed in {CERTIFICATE_FROM}: compare "
        f"levels from {CERTIFICATE_FROM}. Georgia {ga['year']}: "
        f"{ga[KEY_METRIC]} ({ga[COUNT]:,} births with reported use; "
        f"{ga[BIRTHS]:,} births, {GEORGIA_LEFT_OUT[ga['year']]} of unknown status "
        "by our calculation)."
    )
    return col


def births_column(f: dict) -> dict:
    """``bp.births_column`` with this topic's description (decision 11: the
    helper's calls births the percent's denominator)."""
    col = bp.births_column(SETTING, denominator=False, also="", race=f["race_mask"])
    col["description"] = (
        "Every live birth to mothers resident in the place, in the group "
        "(OASIS's Births), of known and unknown tobacco status alike. Not the "
        "percent's denominator: OASIS divides by the births of known status, "
        f"which it does not publish (equal to {BIRTHS} only in {EXACT_YEAR}). "
        f"SUM({COUNT}) / SUM({BIRTHS}) over rows with a published count is the "
        "share of all births with reported use, counting unknown status as no "
        "use (where our masks NULL a count, its num_births stays: leave it out "
        "of the sum). The same figures as the births "
        "topic's num_births (its demographic and mother_age rows, NULL on the "
        "same race-group rows: our race mask) and, from 2008, births_by_payer's "
        "payer counts. race_unknown is our subtraction."
    )
    return col


# =============================================================================
# 6. Quality checks (§15b)
# =============================================================================


def quality_checks(proof: bp.ProofTally, f: dict) -> list[dict]:
    """The helper's checks (the proof check's description reworded, decision
    11) plus the percent 0 exactly where the count is 0."""
    checks = bp.quality_checks(
        SETTING, proof.max_gap_births, missing=f["missing"], race=f["race_mask"]
    )
    (proof_check,) = [
        c for c in checks if c["name"] == "percent_is_count_over_known_status_births"
    ]
    proof_check["description"] = (
        f"{KEY_METRIC} = {COUNT} / {BIRTHS} wherever published in {EXACT_YEAR}, "
        "the one year OASIS's denominator is every birth (proved on every bronze "
        "row). In every other year OASIS leaves births of unknown tobacco status "
        f"out of the denominator: where positive, {COUNT} / {KEY_METRIC} is a "
        f"whole number of births between {COUNT} and {BIRTHS} (so {KEY_METRIC} "
        f">= {COUNT} / {BIRTHS}); where 0, {COUNT} is 0."
    )
    zero_check = {
        "name": "percent_zero_exactly_without_reported_use",
        "description": (
            "Where published, the percent is 0 exactly when no birth had "
            "reported tobacco use."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NOT NULL AND "
            f"(({KEY_METRIC} = 0) <> ({COUNT} = 0))"
        ),
        "mustBe": 0,
    }
    return [*checks, zero_check]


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
            f"{bh.SOURCE} (births to mothers that used tobacco during pregnancy "
            "and their percent; birth certificates)"
        ),
        source_url=bh.SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations_text(f, proof),
        usage=usage_text(f, county_names()),
        quality_checks=quality_checks(proof, f),
        # OASIS withholds percents (never counts): NULL means withheld or
        # undefined; a 0 count is OASIS's own zero (its null cell).
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "smoking during pregnancy",
                "pregnant women smoking",
                "moms who smoke",
                "maternal smoking",
                "prenatal smoking",
                "cigarettes in pregnancy",
                "smoking and babies",
                "births to smokers",
                "medicaid moms smoking",
            ],
            "es": [
                "fumar durante el embarazo",
                "embarazadas que fuman",
                "madres fumadoras",
                "tabaquismo materno",
                "tabaco prenatal",
                "cigarrillos en embarazo",
                "bebés y tabaco",
                "nacimientos de madres fumadoras",
                "medicaid madres fumadoras",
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
    # on the manifest. OASIS's figures (pins, gaps) are checked first, then
    # our 20%-missing mask (Shane, 2026-10-29, decision 4) NULLs the rows
    # with over 20% of births of unknown status.
    pre = facts(gold, manifest, proof)
    # Decision 3's race mask (the births topic's share), then decision 4 with
    # its bounded extension.
    gold, race = bp.mask_unknown_race(gold, SETTING, manifest)
    gold, missing = bp.mask_missing_share(gold, SETTING, manifest)
    f = masked_facts(gold, manifest, pre, missing, race)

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

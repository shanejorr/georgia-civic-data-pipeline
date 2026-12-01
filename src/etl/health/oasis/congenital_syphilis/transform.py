"""Transform OASIS STD data into congenital_syphilis.

New cases of congenital syphilis (syphilis passed from a pregnant woman to her
baby) among Georgia residents, by county of residence, Georgia and its 159
counties, 2000-2023: OASIS's case rate per 100,000 live births (key metric),
the number of cases and the live births it divides by, overall, by race and
ethnicity (platform race groups) and by the baby's sex.

Bronze: the shared directories ``data/bronze/health/oasis/dtt_std`` (the STD
module's GetData responses: one ``none``, ``race-eth`` and ``sex`` response
a year, each with all 12 causes, Congenital Syphilis among them) and
``data/bronze/health/oasis/dtt_birth`` (OASIS's births module, for
``num_births``). ``topic-status.yaml`` lists both in this topic's ``bronze:``
field. Reading, the suppression-aware cross-checks, the race and sex rows,
``race_unknown``, the unknown-share bounds and the row drops are
``src/etl/health/oasis/_std.py`` (shared with
``sexually_transmitted_infections``; its ``Layout`` gained the births
denominator and the no-age-adjusted-rate option for this topic); births are
``_infant.read_births`` (the infant-death topics' reader and checks).

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC, family 1 "sexually transmitted infection case", shared with
``sexually_transmitted_infections``): cases and the case rate per 100,000
live births measure the same event, and live births are the rate's
denominator. Congenital syphilis is its own topic because its rate divides by
births, not population, and OASIS publishes no age-adjusted rate for it.

Key metric (§4c): ``congenital_syphilis_rate_per_100k_births``
(``rate_per_population``), a plain ratio of two published counts, so
``num_congenital_syphilis_cases`` and ``num_births`` are its
``metric_component`` numerator and denominator (the infant-death precedent;
no ``pooled_rates``). The age-adjusted measure is never published for this
cause (coded ``-2`` wherever a case is shown, ``-6`` beside a hidden ``-6``
count, 0 or ``-6`` where there is none; ``_std.check_no_adjusted_rate``
proves it every year), so it is not a gold column.

Decisions (the run report lists each as made here):

1. **Years 2000-2023**: the STD page ends in 2023 (``_std.EXPECTED_YEARS``);
   births are read for the same years.
2. **Whose residence, race and year.** OASIS counts every STD by place of
   residence (DefSTD.html) and says nothing more for this cause; CDC's
   national congenital syphilis counts are by the mother's residence, the
   mother's race and Hispanic ethnicity, and the year of birth (CDC STD
   Surveillance technical notes). The rate's race-group denominators are
   births by the mother's race and ethnicity (proved below; OASIS's KDISTD
   page on imputing the mother's race in birth data), so the race groups are
   read as the mother's (our reading, said in ``limitations``). Sex is the
   baby's: cases split about evenly, and the sex rates divide by live births
   of that sex (decision 4).
3. **The denominator is live births** (DefSTD.html "STD Rate": "For
   Congenital Syphilis rate, number of births is used as a denominator";
   KDISTD: live births only since 2022-01-11). ``num_births`` is the births
   module's ``Births`` for the same year, place and group (``all`` and the
   seven race groups by the mother's race); cases x 100,000 / births
   reproduces every published rate on those rows (``_std.check_crude_rate``).
4. **Sex rows have no births count**: the births module has no sex
   breakdown, so ``num_births`` is NULL on male and female rows (deriving it
   would be our calculation) and their rate is OASIS's as published. The run
   proves it is per 100,000 live births of that sex: each published sex rate
   implies a whole number of births, and where both sexes are published the
   two add up to the place's live births exactly (:func:`check_sex_rates`).
5. **Suppression is OASIS's** (DefSTD.html NA4/NA5): a county count of 1-4
   (``-7``) and any count of a group with fewer than 100 live births in the
   place and at least one case (``-6``, the state included) are NULL with the
   rate; rates on 1-4 cases (``-5``) are NULL. The run proves every ``-6``
   count of the all and race rows is a group with under 100 births and every
   ``-7`` a county group with 100 or more (:func:`check_count_codes`).
   ``race_unknown`` is NULL only where OASIS hides a count it subtracts
   (Shane's looser rule, 2026-10-29, ``_std`` decision 3): where OASIS hides
   only its own unknown-ethnicity or unknown-race cell, OASIS's table gives
   the same figure, so it reveals nothing hidden (Georgia's race_unknown in
   7 years the strict rule withheld, and one county value).
6. **No rate on no births** (``_std`` decision 7, the rate helper's
   no-population mask on births): OASIS shows a rate of 0 for a group with no
   live births in the place; the rate is NULL there, count kept (0).
7. **Race groups not recorded: rows dropped** (``_std`` decision 5;
   Shane's rule of 2026-10-29: drop a row when no value can exist): STD case
   reports recorded no pacific_islander case in 2000-2007 and no multiracial
   case in 2000-2007 and 2009. A statewide 0 is ordinary for congenital
   syphilis, so this topic's own zeros prove nothing; the evidence is
   Georgia's STI total in the same responses, 0 for exactly those group-years
   (``_std.check_unrecorded_evidence``), and this topic's counts there are
   all 0 (``_std.apply_drops`` checks it, then drops the rows, recorded as
   filtered).
8. **Unknown sex** (two places in 2000, hidden) is in ``all`` only.
9. **Pinned figures** (every figure the prose quotes): Georgia 2023 127
   cases, 101.6 per 100,000, 125,005 births; 2015 23 cases, 17.5; 2000 21
   cases, 15.9; 2005's 2 cases (rate withheld); the 2023 race and sex
   counts; ``_std.assert_pins`` stops the run if any moves (checked before
   decision 10's mask).
10. **Race mask at 20% unknown** (Shane, 2026-10-29, decision 3; the
   two-event rule of 2026-10-30), on the seven race groups only (the row and
   the all, sex and race_unknown rows stay), one half per event:
   - **cases**: their counts are NULL where race or ethnicity is unknown for
     more than 20% of the place-year's cases (``race_unknown`` ÷ ``all``).
     Where race_unknown or all is NULL the share is bounded on OASIS's whole
     race x ethnicity table (``_std.unknown_share_bounds``, exact since the
     second review round) and masked only where surely above 20%, the
     county-years whose total OASIS hides included. Where that range
     straddles 20%, the year's joint program bounds it again on every
     county's table together with County Summary (the counties' sum) and
     Georgia (``_std.JointProgram``; third review round, 2026-10-30, the
     orchestrator's ruling that any identity OASIS's tables satisfy
     counts): Cobb 2021, the one such county-year, is at most 20% and kept.
     A place-year with no case has no case share: its zeros are exact and
     stay.
   - **births**: their ``num_births`` are NULL where the mother's race is
     unknown for more than 20% of the place-year's live births (all's births
     minus the seven groups', read from the births module before decision
     7's drops): the county-years the ``births`` topic masks (97, 2000-2012,
     checked against its gold 2026-10-30). Never because of the case share.
   - the rate is NULL wherever either count is.
   Georgia is never masked (cases at most 19%, births at most 5% unknown).

Reading: gzipped JSON API responses, which ``read_bronze_file`` does not
read; each goes through the shared decoder (``_dtt.decode``, which raises
unless the value count is exactly rows x measures). Rows per response are on
the manifest (``files_processed``), and every decoded row not carried to gold
is recorded as filtered with its reason (the STI causes as
``causes_kept_by_another_topic``).

Dedup tie-break: a documented no-op (each key is built once; ``sort_col`` =
``num_congenital_syphilis_cases`` would keep the published count), after the
collision guard (``_std.finish_year``).

§4b masks: decisions 6 and 10 (decision 7 drops rows; decision 10 is a
quality mask, not disclosure control). Counts are whole
numbers >= 0 and rates >= 0
wherever published; extreme-but-conceivable rates (few births) are preserved
(the highest is on the manifest note ``prose_facts``).

Quality checks authored (§15b): rate = cases x 100,000 / births; rates NULL
on 1-4 cases, wherever the count is hidden and wherever births are NULL
(male and female aside); zero cases -> rate 0 where published; no rate
without births; no county count of 1-4; no published case on fewer than
100 births; Georgia's counts always published (outside race_unknown and the
case mask) and its births always; births NULL on race_unknown, male and
female, never on all, and on the race groups all seven together; race
groups add up to all where published and never exceed it; male + female
never exceed all; race-group births never exceed all's; county counts plus
one per hidden county cell never exceed Georgia's, and equal it where none
is hidden; county births never exceed Georgia's and equal it where none is
masked; the unrecorded rows stay dropped; both halves of the race mask hold
both ways against their listed place-years (a race group's case count NULL
elsewhere only beside a NULL race_unknown, its births never) and a
place-year with no case keeps every count; the full grid (less the
dropped rows); tract_geoid NULL; year >= 2000.

Usage:
    uv run python -m src.etl.health.oasis.congenital_syphilis.transform
"""

from __future__ import annotations

import gc
import logging
from collections.abc import Mapping
from pathlib import Path

import polars as pl

from src.datatalk.answerer import _truncate_at_sentence
from src.etl.health.oasis import _infant, _std
from src.etl.health.oasis import _rate_topic as rt
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "congenital_syphilis"
BRONZE_DIR = _std.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/congenital_syphilis")
EXPECTED_YEARS = _std.EXPECTED_YEARS
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"

BIRTHS = _infant.BIRTHS  # "num_births"
MEASURES = _std.measures(
    count_col="num_congenital_syphilis_cases",
    crude_col="congenital_syphilis_rate_per_100k_births",
    # OASIS's age-adjusted measure is decoded (the request carries it) and
    # proved never published, then left out of gold (decision 2 above).
    adjusted_col="_age_adjusted_rate_not_published",
)
KEY_METRIC = MEASURES.crude_col
COUNT = MEASURES.count_col
SEX_GROUPS = tuple(rt.SEX_GROUPS)

NO_BIRTHS_REASON = (
    "no live births in the place and group (num_births 0): OASIS shows a rate "
    "of 0 (its null, zero), but a rate per 100,000 live births with no births "
    "is undefined; NULL, count kept as published (0)"
)
LAYOUT = _std.Layout(
    measures=MEASURES,
    category=None,
    denominator=BIRTHS,
    adjusted=False,
    # The births module has no sex breakdown and race_unknown is our
    # residual, so these groups have no published births (decision 4).
    no_denominator=(rt.RACE_UNKNOWN, *SEX_GROUPS),
    no_denominator_reason=NO_BIRTHS_REASON,
    denominator_label="births",
)
STANDARD_COLUMNS = LAYOUT.standard_columns
TARGET_TYPES = LAYOUT.target_types
METRIC_COLUMNS = LAYOUT.metric_columns  # key metric, count, births
NATURAL_KEYS = LAYOUT.natural_keys

# The one cause this topic keeps (OASIS label -> code; no category column).
LABELS: dict[str, str] = {_std.CONGENITAL: "congenital_syphilis"}

# OASIS's count codes, worded for this cause (DefSTD.html NA4/NA5; NA4's
# denominator is live births here, checked by check_count_codes).
COUNT_CODE_REASONS: dict[int, str] = {
    -6: (
        "the group had fewer than 100 live births in the place and at least one "
        "case: OASIS hides the number and its rate at every level, the state "
        "included"
    ),
    -7: (
        "a county had 1-4 cases: OASIS hides county counts under 5 (Georgia's "
        "own small counts are shown)"
    ),
}
RATE_CODE_REASONS: dict[int, str] = {
    -5: "OASIS withholds rates based on 1-4 cases",
    -6: COUNT_CODE_REASONS[-6],
}

NUM_PLACES = 160  # Georgia + 159 counties
# Decision 7: the unrecorded race groups' rows, dropped.
DROPS = _std.unrecorded_drops()
ROWS_BY_YEAR = {
    year: NUM_PLACES
    * (len(rt.DEMOGRAPHICS) - sum(year in ys for ys in _std.UNRECORDED.values()))
    for year in EXPECTED_YEARS
}
# Decision 10 (the two-event rule): the columns each half of the race mask
# NULLs on the seven race groups, and its manifest reasons.
CASE_MASK_COLUMNS = [COUNT, KEY_METRIC]
BIRTHS_MASK_COLUMNS = [BIRTHS, KEY_METRIC]
CASE_MASK_REASON = (
    "race or ethnicity unknown for more than 20% of the place-year's cases "
    "(race_unknown / all; where OASIS hides a count, surely so on its whole "
    "race x ethnicity table, a hidden total included): each known race "
    "group's cases and rate are NULL, births and row kept (our mask)"
)
BIRTHS_MASK_REASON = (
    "the mother's race or ethnicity unknown for more than 20% of the "
    "place-year's live births (1 - the seven groups' births / all's; the "
    "county-years the births topic masks): each known race group's births and "
    "rate are NULL, cases and row kept (our mask)"
)

# =============================================================================
# 2. Pins (Georgia unless a county is named; rates at OASIS's 0.1)
# =============================================================================


def _ga(year: int, demographic: str = "all", **values) -> dict:
    return _std.pin(None, year, demographic, {}, **values)


GA_2023 = {COUNT: 127, KEY_METRIC: 101.6, BIRTHS: 125_005}
GA_2015 = {COUNT: 23, KEY_METRIC: 17.5, BIRTHS: 131_333}
GA_2000 = {COUNT: 21, KEY_METRIC: 15.9, BIRTHS: 132_286}
GA_2005 = {COUNT: 2, KEY_METRIC: None}  # the low: rate withheld (1-4 cases)
RACE_2023 = {"black": 77, "white": 33, "hispanic": 12, "multiracial": 2}
SEX_2023 = {"male": (59, 92.7), "female": (68, 110.9)}
# Births to multiracial and white mothers across the revised birth
# certificate (mid-2007): the race-group denominators' recording break.
# Checked on the births module as read (check_birth_break): decision 7 drops
# multiracial's rows of 2000-2007 from gold.
BIRTH_BREAK = {
    "multiracial": {2006: 648, 2007: 3_538, 2008: 6_961},
    "white": {2007: 66_940, 2008: 57_568},
}

PINS = [
    _ga(2023, **GA_2023),
    _ga(2015, **GA_2015),
    _ga(2000, **GA_2000),
    _ga(2005, **GA_2005),
    *[_ga(2023, demo, **{COUNT: n}) for demo, n in RACE_2023.items()],
    *[_ga(2023, sex, **{COUNT: n, KEY_METRIC: r}) for sex, (n, r) in SEX_2023.items()],
]

# =============================================================================
# 3. Pipeline steps
# =============================================================================


class Capture:
    """``_std.build_gold``'s ``on_year`` hook: per year, Georgia's STI total
    per race group (decision 7's evidence), this cause's coded counts on the
    all and race rows (decision 5's proof) and its unknown-share bounds per
    place (decision 10), from the responses as read, before the STI causes
    are filtered out."""

    def __init__(self) -> None:
        self.sti_totals: dict[int, dict[str, int | None]] = {}
        self.coded: list[pl.DataFrame] = []
        self.bounds: list[pl.DataFrame] = []
        self.births: list[pl.DataFrame] = []
        # Georgia's births per group and year (check_birth_break).
        self.georgia_births: dict[int, dict[str, int]] = {}
        self.counties = sorted(rt.county_fips_map(BRONZE_DIR))

    def read_births(self, year: int, checks: dict) -> tuple[pl.DataFrame, int]:
        """``_infant.read_births`` (``build_gold``'s ``population``), keeping
        each place's births and the seven race groups' sum (decision 10's
        births share, read before decision 7's drops remove groups)."""
        frame, read = _infant.read_births(year, checks)
        self.georgia_births[year] = dict(
            frame.filter(pl.col(rt.GEO) == rt.STATE)
            .select("demographic", BIRTHS)
            .iter_rows()
        )
        known = pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS)
        self.births.append(
            frame.group_by(rt.GEO)
            .agg(
                b_all=pl.col(BIRTHS).filter(pl.col("demographic") == "all").first(),
                b_known=pl.col(BIRTHS).filter(known).sum(),
                n_known=known.sum(),
            )
            .with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        )
        return frame, read

    def __call__(self, year: int, frames: Mapping[str, pl.DataFrame]) -> None:
        self.sti_totals[year] = _std.sti_total_by_race(frames, MEASURES)
        # Decision 10: the unknown share of this cause's cases, per place:
        # its own table, then, where that straddles 20%, every county's
        # table with County Summary (the counties' sum) and Georgia.
        bounds = _std.unknown_share_bounds(
            frames["race-eth"],
            COUNT,
            _std.CONGENITAL,
            summary=frames[_std.COUNTY_SUMMARY_RACE_ETH],
            counties=self.counties,
        )
        self.bounds.append(
            bounds.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        )
        code = COUNT + rt.CODE
        none = frames["none"].filter(pl.col("Cause") == _std.CONGENITAL)
        races = rt.race_eth_rows(
            frames["race-eth"].filter(pl.col("Cause") == _std.CONGENITAL)
        ).filter(pl.col("demographic") != "all")
        self.coded.append(
            pl.concat(
                [
                    none.select(rt.GEO, pl.lit("all").alias("demographic"), code),
                    races.select(rt.GEO, "demographic", code),
                ]
            )
            .filter(pl.col(code).is_not_null())
            .with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        )


def check_count_codes(gold: pl.DataFrame, capture: Capture) -> dict[str, int]:
    """Decision 5: every ``-6`` count of the all and race rows is a group with
    fewer than 100 live births in the place, every ``-7`` a county group with
    100 or more (NA4 on births; NA5 on counties). Returns the rows per code."""
    code = COUNT + rt.CODE
    fips = rt.county_fips_map(BRONZE_DIR)
    coded, _ = rt.attach_geography(pl.concat(capture.coded), fips)
    keyed = coded.with_columns(pl.col("county_fips").fill_null("GA"))
    births = gold.select(
        "year", pl.col("county_fips").fill_null("GA"), "demographic", BIRTHS
    )
    joined = keyed.join(births, on=["year", "county_fips", "demographic"], how="left")
    bad = joined.filter(
        pl.col(BIRTHS).is_null()
        | ((pl.col(code) == -6) & (pl.col(BIRTHS) >= 100))
        | (
            (pl.col(code) == -7)
            & ((pl.col(BIRTHS) < 100) | (pl.col("county_fips") == "GA"))
        )
        | ~pl.col(code).is_in([-6, -7])
    )
    if bad.height:
        raise ValueError(f"count codes do not follow NA4/NA5 on births: {bad.head()}")
    return {
        str(k): int(v) for k, v in joined.group_by(code).len().sort(code).iter_rows()
    }


def check_sex_rates(gold: pl.DataFrame) -> dict[str, int]:
    """Decision 4: every published male or female rate is per 100,000 live
    births of that sex. Each implies a whole number of births (cases x
    100,000 / rate), and where both sexes have one the two add up to the
    place's live births (the all row's num_births) exactly."""
    sex = gold.filter(
        pl.col("demographic").is_in(SEX_GROUPS) & (pl.col(KEY_METRIC) > 0)
    ).with_columns(implied=pl.col(COUNT) * 100_000 / pl.col(KEY_METRIC))
    frac = sex.filter((pl.col("implied") - pl.col("implied").round(0)).abs() > 1e-6)
    if frac.height:
        raise ValueError(f"sex rate implies a fractional births count: {frac.head()}")
    keys = ["year", "county_fips"]
    pairs = (
        sex.pivot(on="demographic", index=keys, values="implied")
        .drop_nulls()
        .join(
            gold.filter(pl.col("demographic") == "all").select(*keys, BIRTHS),
            on=keys,
            how="left",
            nulls_equal=True,
        )
    )
    bad = pairs.filter(
        (pl.col("male") + pl.col("female") - pl.col(BIRTHS)).abs() > 1e-6
    )
    if bad.height or pairs.filter(pl.col(BIRTHS).is_null()).height:
        raise ValueError(f"male + female births differ from all's: {bad.head()}")
    return {
        "sex_rates_whole_births": sex.height,
        "sex_pairs_add_to_births": pairs.height,
    }


def check_no_births_mask(gold: pl.DataFrame, manifest: TransformManifest) -> int:
    """Decision 6: the manifest's masked-value total (what null_meaning
    quotes) is exactly the gold rows with no births and no cases, all
    without a rate. Run before the race mask, which NULLs some counts."""
    masked = _std.masked_count(manifest, KEY_METRIC, NO_BIRTHS_REASON)
    no_births = gold.filter((pl.col(BIRTHS) == 0) & (pl.col(COUNT) == 0))
    left = no_births.filter(pl.col(KEY_METRIC).is_not_null())
    positive = gold.filter((pl.col(BIRTHS) == 0) & (pl.col(COUNT) > 0))
    if left.height or positive.height or masked != no_births.height:
        raise ValueError(
            f"no-births mask: manifest {masked}, gold {no_births.height} rows "
            f"({left.height} still with a rate, {positive.height} with cases)"
        )
    return masked


def race_unknown_facts(gold: pl.DataFrame) -> dict[str, int]:
    """race_unknown rows NULL by ``_std``'s rule (decision 5; the race mask
    never touches race_unknown), and the county values above 0 the looser
    rule gives (OASIS's own table gives each)."""
    rows = gold.filter(pl.col("demographic") == rt.RACE_UNKNOWN)
    county = rows.filter(pl.col("county_fips").is_not_null())
    return {
        "null_rows": rows[COUNT].null_count(),
        "county_above_0": county.filter(pl.col(COUNT) > 0).height,
    }


def check_birth_break(capture: Capture) -> dict:
    """The births-by-mother's-race break the prose quotes (``BIRTH_BREAK``
    and multiracial's 2000-2006 range), on Georgia's births as the births
    module gives them; stops the run if one moves."""
    ga = capture.georgia_births
    for demo, by_year in BIRTH_BREAK.items():
        for year, n in by_year.items():
            if ga[year][demo] != n:
                raise ValueError(
                    f"births {demo} {year}: {ga[year][demo]}, pinned {n}; "
                    "update BIRTH_BREAK and the prose"
                )
    early = [ga[year]["multiracial"] for year in range(EXPECTED_YEARS[0], 2007)]
    return {"multiracial_births_2000_2006": [min(early), max(early)]}


def births_unknown_shares(capture: Capture) -> pl.DataFrame:
    """Decision 10: each place-year's share of live births whose mother's
    race is unknown (all's births minus the seven race groups', from the
    births module as read, before any group's rows are dropped)."""
    births, _ = rt.attach_geography(
        pl.concat(capture.births), rt.county_fips_map(BRONZE_DIR)
    )
    if births.filter(pl.col("n_known") != len(rt.KNOWN_RACE_GROUPS)).height:
        raise ValueError("births: a place lacks one of the seven race groups")
    return births.select(
        "year",
        "county_fips",
        pl.when(pl.col("b_all") > 0)
        .then((pl.col("b_all") - pl.col("b_known")) / pl.col("b_all"))
        .alias("births_share"),
    )


def mask_unknown_race(
    gold: pl.DataFrame, capture: Capture, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict, dict[str, list[tuple[int, str | None]]]]:
    """Decision 10, the two-event rule: the seven race groups' cases (and
    rate) NULL where the case share is surely above 20%, their births (and
    rate) NULL where the births share is above 20%. A place-year with no
    case has no case share, so its exact zeros stay. Returns gold, the
    outcomes (manifest note ``unknown_share_outcomes``) and each half's
    masked place-years (``cases``, ``births``), which the contract lists."""
    keys = ["year", "county_fips"]
    threshold = rt.UNKNOWN_RACE_SHARE_MAX
    bounds, _ = rt.attach_geography(
        pl.concat(capture.bounds), rt.county_fips_map(BRONZE_DIR)
    )
    # Where race_unknown is published the case share is exactly race_unknown
    # / all (0 cases: no share).
    published = gold.filter(
        (pl.col("demographic") == rt.RACE_UNKNOWN) & pl.col(COUNT).is_not_null()
    ).join(bounds, on=keys, how="left", nulls_equal=True)
    has_cases = pl.col("all_count") > 0
    off = published.filter(
        pl.col("all_count").is_null()
        | (~has_cases & ((pl.col(COUNT) != 0) | (pl.col("status") != "no_cases")))
        | (
            has_cases
            & (
                (pl.col("share_lo") != pl.col("share_hi"))
                | (
                    (pl.col(COUNT) / pl.col("all_count") - pl.col("share_lo")).abs()
                    > 1e-9
                )
            )
        )
    )
    if off.height:
        raise ValueError(f"case share differs from race_unknown / all: {off.head()}")
    case_over, outcomes = _std.unknown_share_outcomes(bounds)
    births = births_unknown_shares(capture)
    births_over = births.filter(pl.col("births_share") > threshold).select(keys)
    race = pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS)
    # The race groups' published zeros the case half NULLs where OASIS hides
    # the place-year's total (counted before the mask).
    hidden_total = bounds.filter(
        pl.col("all_count").is_null() & (pl.col("status") == "over")
    ).select(keys)
    zeros_hidden_total = (
        gold.join(hidden_total, on=keys, how="semi", nulls_equal=True)
        .filter(race & (pl.col(COUNT) == 0))
        .height
    )
    gold, case_hit, case_cells = _std.mask_race_groups(
        gold, case_over, CASE_MASK_COLUMNS
    )
    gold, births_hit, births_cells = _std.mask_race_groups(
        gold, births_over, BIRTHS_MASK_COLUMNS
    )
    for reason, cells in (
        (CASE_MASK_REASON, case_cells),
        (BIRTHS_MASK_REASON, births_cells),
    ):
        for col, per_year in cells.items():
            if per_year:
                manifest.record_masked(
                    col, sum(per_year.values()), reason, years=sorted(per_year)
                )
    over = pl.concat([case_hit, births_hit]).unique()
    manifest.notes[rt.UNKNOWN_RACE_NOTE] = {
        str(y): int(n) for y, n in over.group_by("year").len().sort("year").iter_rows()
    }
    both = case_hit.join(births_hit, on=keys, how="semi", nulls_equal=True)
    county = bounds.filter(pl.col("county_fips").is_not_null())
    joint = county.filter(pl.col("bound") == "joint").sort(keys)
    georgia = sorted(over.filter(pl.col("county_fips").is_null())["year"].to_list())
    out = {
        "case_share_outcomes": outcomes,
        "place_years_masked": over.height,
        "georgia_years_masked": georgia,
        "masked_by_cases": case_hit.height,
        "masked_by_cases_where_total_hidden": hidden_total.height,
        "masked_by_births": births_hit.height,
        "masked_by_both": both.height,
        "published_zeros_masked_where_total_hidden": zeros_hidden_total,
        "county_case_share_undetermined_unmasked": county.filter(
            pl.col("status") == "straddles"
        ).height,
        "county_case_share_settled_jointly": {
            status: [
                [y, c]
                for y, c in joint.filter(pl.col("status") == status)
                .select(keys)
                .iter_rows()
            ]
            for status in ("over", "within", "straddles")
        },
        "georgia_case_share_max": round(
            bounds.filter(pl.col("county_fips").is_null())["share_lo"].max(), 4
        ),
        "georgia_births_share_max": round(
            births.filter(pl.col("county_fips").is_null())["births_share"].max(), 4
        ),
        "cells_masked": {
            "cases": {c: sum(v.values()) for c, v in case_cells.items()},
            "births": {c: sum(v.values()) for c, v in births_cells.items()},
        },
    }
    manifest.add_note("unknown_share_outcomes", out)
    listed = {
        half: sorted(hit.select(keys).iter_rows(), key=lambda r: (r[0], r[1] or ""))
        for half, hit in (("cases", case_hit), ("births", births_hit))
    }
    return gold, out, listed


def check_count_nulls(
    gold: pl.DataFrame,
    manifest: TransformManifest,
    codes: dict[str, dict[str, int]],
    race_unknown_null: int,
) -> None:
    """The parts each count's ``null_meaning`` quotes add up to its NULLs in
    gold: cases (OASIS's codes, the race_unknown rule, the case half of the
    race mask) and births (the groups without births, the births half)."""
    masked = _std.masked_count(manifest, COUNT, CASE_MASK_REASON)
    parts = sum(codes[COUNT].values()) + race_unknown_null + masked
    if parts != gold[COUNT].null_count():
        raise ValueError(
            f"{COUNT} null_meaning parts {parts:,} != {gold[COUNT].null_count():,} "
            "NULLs in gold"
        )
    no_births = gold.filter(pl.col("demographic").is_in(LAYOUT.no_denominator)).height
    births = no_births + _std.masked_count(manifest, BIRTHS, BIRTHS_MASK_REASON)
    if births != gold[BIRTHS].null_count():
        raise ValueError(
            f"{BIRTHS} null_meaning parts {births:,} != "
            f"{gold[BIRTHS].null_count():,} NULLs in gold"
        )


def _state(gold: pl.DataFrame, demographic: str = "all") -> pl.DataFrame:
    return gold.filter(
        pl.col("county_fips").is_null() & (pl.col("demographic") == demographic)
    ).sort("year")


def hidden_lone_county(gold: pl.DataFrame) -> pl.DataFrame:
    """Year-group pairs in which exactly one county count is hidden and
    Georgia's is published: Georgia minus the published counties then equals
    the hidden county's count (OASIS's own table allows it; County Summary
    equals Georgia for this cause). Reported, not masked (judgment item)."""
    return (
        gold.filter(pl.col("demographic") != rt.RACE_UNKNOWN)
        .group_by("year", "demographic")
        .agg(
            state=pl.col(COUNT).filter(pl.col("county_fips").is_null()).first(),
            hidden=pl.col(COUNT)
            .filter(pl.col("county_fips").is_not_null())
            .null_count(),
        )
        .filter((pl.col("hidden") == 1) & pl.col("state").is_not_null())
        .sort("year", "demographic")
    )


def facts(
    gold: pl.DataFrame,
    manifest: TransformManifest,
    capture_codes: dict[str, int],
    sex_checks: dict[str, int],
    no_births: int,
    race_unknown: dict[str, int],
    lone: pl.DataFrame,
    mask: dict,
    dropped: dict[str, int],
    birth_break: dict,
) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest
    (pins and ``lone``, OASIS's own suppression, before the race mask)."""
    state = _state(gold)
    low = state.sort(COUNT).row(0, named=True)
    if (low["year"], low[COUNT]) != (2005, GA_2005[COUNT]):
        raise ValueError(f"Georgia's fewest cases: {low}; re-pin GA_2005")
    peak = state.sort(COUNT, descending=True).row(0, named=True)
    if peak["year"] != EXPECTED_YEARS[-1]:
        raise ValueError(f"Georgia's most cases are not in the last year: {peak}")
    counties = gold.filter(
        pl.col("county_fips").is_not_null() & (pl.col("demographic") == "all")
    )
    last = counties.filter(pl.col("year") == EXPECTED_YEARS[-1])
    published = gold.filter(pl.col(COUNT) > 0)
    top = gold.sort(KEY_METRIC, descending=True, nulls_last=True).row(0, named=True)
    sexes = (
        state.select("year", pl.col(COUNT).alias("all"))
        .join(_state(gold, "male").select("year", pl.col(COUNT).alias("m")), on="year")
        .join(
            _state(gold, "female").select("year", pl.col(COUNT).alias("f")), on="year"
        )
        .filter(pl.col("m") + pl.col("f") != pl.col("all"))
    )
    out = {
        "georgia_fewest_cases": [low["year"], low[COUNT]],
        "rise_2015_to_last": {
            "cases": round(GA_2023[COUNT] / GA_2015[COUNT], 2),
            "rate": round(GA_2023[KEY_METRIC] / GA_2015[KEY_METRIC], 2),
        },
        "black_share_last_year": round(RACE_2023["black"] / GA_2023[COUNT], 4),
        "counties_last_year": {
            "with_published_cases": last.filter(pl.col(COUNT) > 0).height,
            "hidden_1_to_4_or_few_births": last[COUNT].null_count(),
            "zero": last.filter(pl.col(COUNT) == 0).height,
        },
        "county_rows_hidden_share": round(
            counties[COUNT].null_count() / counties.height, 4
        ),
        "rows_with_published_case": published.height,
        "rows_with_published_case_and_rate": published[KEY_METRIC].drop_nulls().len(),
        "years_male_plus_female_short_of_all": sexes["year"].to_list(),
        **birth_break,
        "count_codes_on_all_and_race_rows": capture_codes,
        "sex_rate_checks": sex_checks,
        "race_unknown_null_rows": race_unknown["null_rows"],
        "race_unknown_county_above_0": race_unknown["county_above_0"],
        "race_mask": mask,
        "rows_dropped": dropped,
        "georgia_race_unknown_null_years": _state(gold, rt.RACE_UNKNOWN)
        .filter(pl.col(COUNT).is_null())["year"]
        .to_list(),
        "no_births_masked": no_births,
        "hidden_lone_county": lone.select("year", "demographic").rows(),
        "highest_rate": {
            k: top[k]
            for k in ("year", "county_fips", "demographic", KEY_METRIC, COUNT, BIRTHS)
        },
    }
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 4. Contract prose
# =============================================================================

TITLE = "Congenital Syphilis"
SUMMARY = (
    "Congenital syphilis cases and rates per 100,000 live births by county, "
    f"race and ethnicity, and sex, Georgia, {YEARS_TEXT} (DPH OASIS)."
)


def description_text() -> str:
    return (
        "New cases of congenital syphilis (syphilis passed from a pregnant "
        "woman to her baby) among Georgia residents, by county of residence, "
        f"Georgia and each of its 159 counties, {YEARS_TEXT}, as Georgia DPH's "
        "OASIS publishes them from case reports: the rate per 100,000 live "
        "births (key metric), the number of cases and the live births of the "
        "same year it divides by. Overall, by race and ethnicity (the mother's, "
        "presumably: see limitations) and by the baby's sex. Other sexually "
        "transmitted infections are their own topic, "
        "sexually_transmitted_infections."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    rise = f["rise_2015_to_last"]
    low_year, low_n = f["georgia_fewest_cases"]
    c = f["counties_last_year"]
    mr_lo, mr_hi = f["multiracial_births_2000_2006"]
    last = EXPECTED_YEARS[-1]
    head = (
        "Congenital syphilis cases per 100,000 live births, not per resident, "
        f"by county of residence, {YEARS_TEXT}. Georgia's cases rose from "
        f"{GA_2015[COUNT]} in 2015 to {GA_2023[COUNT]} in {last}. OASIS hides "
        "county counts of 1-4 and nonzero counts on under 100 births (NULL), "
        "and withholds rates on 1-4 cases. Race groups' cases or births are "
        "NULL where over 20% of the place-year's lack race (our mask; it can "
        "hide a 0). Race groups are presumably the mother's; male and female "
        "are the baby's sex, with no births count."
    )
    return (
        f"{head} OASIS publishes no age-adjusted rate for this cause. "
        f"Georgia's rate went from {GA_2015[KEY_METRIC]} in 2015 to "
        f"{GA_2023[KEY_METRIC]} in {last} ({rise['rate']:.1f} times; cases "
        f"{rise['cases']:.1f} times); the fewest cases were {low_n} in "
        f"{low_year}, and {last} is the most. In {last} "
        f"{RACE_2023['black']} of the {GA_2023[COUNT]} cases "
        f"({f['black_share_last_year']:.0%}) were black, {RACE_2023['white']} "
        f"white and {RACE_2023['hispanic']} hispanic. Counts are new cases "
        "reported to DPH (OASIS's definitions: incidence, by place of "
        "residence). OASIS does not say whose residence, race or year it uses "
        "for this cause; CDC's national congenital syphilis counts use the "
        "mother's residence, the mother's race and Hispanic ethnicity, and the "
        "year of birth, and CDC's case definition also counts syphilitic "
        "stillbirths, while the denominator is live births. num_births is "
        "OASIS's births module's count for the place, year and group (all, "
        "and the seven race groups by the mother's race and ethnicity): cases "
        "x 100,000 / births reproduces every published rate. Male and female "
        "rates are OASIS's, per 100,000 live births of that sex (each implies "
        "a whole number of births, and the two add up to the place's births), "
        "but OASIS publishes no births by sex, so num_births is NULL there and "
        "they cannot be pooled. OASIS hides a county's count of 1-4 cases "
        "(code -7) and, at every level, the count of a group with fewer than "
        "100 live births in the place that has a case (-6), with its rate; it "
        "shows Georgia's own small counts and withholds every rate on 1-4 "
        "cases. The platform adds no disclosure suppression of its own and "
        "computes nothing that would reveal a hidden count; its one quality "
        "mask, on race groups (below), can NULL a published count, 0 "
        f"included. In {last}, "
        f"{c['with_published_cases']} counties show cases, "
        f"{c['hidden_1_to_4_or_few_births']} are hidden and {c['zero']} had "
        "none: county rates rest on few cases and swing widely, so combine "
        "years before comparing counties. A place and group with no live "
        "births (num_births 0) has no rate (NULL): OASIS shows 0 there, but "
        "a rate on no births is undefined (our mask; the count stays 0). "
        f"{RACE_SENTENCE} {_georgia_race_unknown_text(f)} "
        f"{_mask_text(f['race_mask'])} pacific_islander has no rows in "
        "2000-2007 and multiracial none in 2000-2007 and 2009: they were not "
        "recorded on STD case reports (no STI case of any kind anywhere those "
        "years; our reading). Race-group rates divide by births by the "
        "mother's race, whose recording changed with the revised birth "
        f"certificate in mid-2007: births to multiracial mothers were "
        f"{mr_lo:,}-{mr_hi:,} a year in 2000-2006, then "
        f"{BIRTH_BREAK['multiracial'][2007]:,} in 2007 and "
        f"{BIRTH_BREAK['multiracial'][2008]:,} in 2008, while births to white "
        f"mothers fell from {BIRTH_BREAK['white'][2007]:,} (2007) to "
        f"{BIRTH_BREAK['white'][2008]:,} (2008), so don't read race-group "
        "rates across 2007-2008 as trends. Cases of unknown sex have no "
        "platform group: they count in all only (Georgia "
        f"{_years_text(f['years_male_plus_female_short_of_all'])}). "
        f"{_std.GEOCODING_SENTENCE} OASIS has revised congenital syphilis "
        "counts after first release (2009-2012, 2014 and 2019; its data "
        "issues page), so older reports can differ. Not served: OASIS's "
        "age-adjusted rate "
        "(never published for this cause), unknown sex and age (cut "
        f"platform-wide). {last} is the newest year OASIS's STD module "
        "offers. tract_geoid is always NULL."
    )


def _georgia_race_unknown_text(f: dict) -> str:
    years = f["georgia_race_unknown_null_years"]
    if not years:
        return "Georgia's race_unknown is published every year."
    return f"Georgia's race_unknown is NULL in {_years_text(years)}."


def _mask_text(mask: dict) -> str:
    """Decision 10's sentences, with the run's counts."""
    georgia = mask["georgia_years_masked"]
    where = f"Georgia in {_years_text(georgia)}" if georgia else "never Georgia"
    undetermined = mask["county_case_share_undetermined_unmasked"]
    return (
        "Our race mask (OASIS's own 20% threshold for missing items) acts on "
        "the seven race groups of a place and year, one count at a time: "
        "where race or ethnicity is unknown for more than 20% of the cases "
        "(race_unknown / all), their case counts are NULL, since each would "
        "miss its share of the unknowns; where the mother's race is unknown "
        "for more than 20% of the live births (all's births minus the race "
        "groups'), their num_births are NULL, since each denominator would run "
        "low; and their rate is NULL wherever either count is. A place-year "
        "with no case has no case share, so its zeros stay. The all, sex and "
        f"race_unknown rows are kept. {mask['place_years_masked']:,} "
        f"place-years are masked ({where}): {mask['masked_by_cases']:,} by "
        f"cases, {mask['masked_by_births']:,} by births. Where a count is "
        "hidden, the case share is bounded on OASIS's whole race x ethnicity "
        "table of the place and, where that leaves it open, on every county's "
        "table together (OASIS's county total is the counties' sum), and "
        "masked only where surely over 20%, including "
        f"{mask['masked_by_cases_where_total_hidden']:,} county-years whose "
        "total OASIS hides (race_unknown at least 1 of at most 4 cases). "
        f"{_joint_text(mask['county_case_share_settled_jointly'], undetermined)}"
    )


def _joint_text(joint: dict[str, list], undetermined: int) -> str:
    """The joint program's outcome on the county-years the own table left
    straddling 20% (decision 10)."""
    n = sum(len(v) for v in joint.values())
    if not n:
        return "No county-year's range straddles 20%."
    s = "s" if n != 1 else ""
    left = f"{undetermined:,} still straddle{'s' if undetermined == 1 else ''} it"
    return (
        f"The {n:,} county-year{s} whose own table leaves the share straddling "
        f"20% {'are' if n != 1 else 'is'} bounded on the county tables together: "
        f"{len(joint['over']):,} surely over 20% (masked), "
        f"{len(joint['within']):,} at most 20% (kept); {left} (unmasked)."
    )


# What Data Talk must read of limitations (its 500-character cut).
LIMITATIONS_CUT_NEEDLES = [
    "1-4",
    "under 100 births",
    "over 20%",
    "our mask",
    "presumably the mother's",
    "baby's sex",
]


# _std's race sentence, with births for population (the rate's denominator).
RACE_SENTENCE = _std.RACE_SENTENCE.replace("it has no population", "it has no births")
if RACE_SENTENCE == _std.RACE_SENTENCE:
    raise ValueError("_std.RACE_SENTENCE changed: re-word RACE_SENTENCE")


def _years_text(years: list[int]) -> str:
    if not years:
        return "no year"
    if len(years) == 1:
        return str(years[0])
    return ", ".join(str(y) for y in years[:-1]) + f" and {years[-1]}"


USAGE = (
    f"Follow Georgia or a county over time, or compare places, with {KEY_METRIC} "
    "(cases per 100,000 live births); never add or average it across rows. To "
    f"combine several places or years, add the counts: SUM({COUNT}) * 100000 / "
    f"SUM({BIRTHS}) over rows where both are published. Never compute it for a "
    "single row: where OASIS withholds a rate (1-4 cases), that would rebuild "
    "what OASIS withholds. A NULL count is OASIS's suppression (1-4 cases in a "
    "county, or a group with fewer than 100 births and a case), race_unknown's "
    "rule, or, on a race group, our race mask, which can hide a 0: a sum over "
    "places with NULL counts is a lower bound. A race group's num_births is "
    "NULL where the mother's race is mostly unknown, so a pooled race-group "
    "rate over counties leaves those counties out. Male and female rows have "
    "no births, so they never pool. Pin demographic = 'all' for totals. County "
    "rates rest on few cases: combine several years before ranking counties. "
    "Read directly with DuckDB over Parquet."
)


def _rate_null_meaning(
    codes: Mapping[str, int], no_births: int, race_masked: int
) -> str:
    parts = []
    for code in sorted((int(c) for c in codes), reverse=True):
        reason = RATE_CODE_REASONS.get(code)
        if reason is None:
            raise ValueError(f"no wording for OASIS rate code {code}")
        parts.append(f"{reason} (code {code}, {codes[str(code)]:,} rows)")
    parts.append(
        "no live births in the place and group (num_births 0) and no cases, "
        "where OASIS shows 0: a rate on no births is undefined (our mask, "
        f"{no_births:,} rows)"
    )
    return (
        "No rate: "
        + "; ".join(parts)
        + " (row counts are totals over all years). Also NULL: race_unknown "
        "rows (our residual of cases only), and the race groups' rates wherever "
        "our race mask NULLs either count: the cases where race or ethnicity is "
        "unknown for more than 20% of the place-year's cases, the births where "
        "the mother's race is unknown for more than 20% of its live births "
        f"({race_masked:,} rows; see limitations). Male and female rows have "
        "OASIS's rate (per 100,000 live births of that sex) where published, "
        "though their births are NULL. Never recompute a withheld rate from the "
        "counts."
    )


def column_specs(codes: dict[str, dict[str, int]], f: dict, manifest) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    top = f["highest_rate"]
    race_masked = {
        COUNT: _std.masked_count(manifest, COUNT, CASE_MASK_REASON),
        BIRTHS: _std.masked_count(manifest, BIRTHS, BIRTHS_MASK_REASON),
        KEY_METRIC: _std.masked_count(manifest, KEY_METRIC, CASE_MASK_REASON)
        + _std.masked_count(manifest, KEY_METRIC, BIRTHS_MASK_REASON),
    }
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2023,
            "description": (
                f"Calendar year OASIS assigns the case, {YEARS_TEXT} (OASIS does "
                "not say which date; CDC's national congenital syphilis counts "
                "use the year of birth). Births are the same calendar year's."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit FIPS of the county of residence (FK to the counties "
                "dimension; for this cause presumably the mother's, CDC's "
                "convention); NULL on Georgia's statewide row."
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
                "Other Pacific Islander) and multiracial, presumably the "
                "mother's (the rate divides by births by the mother's race and "
                "ethnicity), plus race_unknown (our calculation: all minus those "
                "seven; NULL wherever OASIS hides a count it subtracts); gender "
                "male and female, the baby's sex (cases of unknown sex are in all "
                "only). The race groups add up to all where every count is "
                "published; their cases, births and rates can be NULL where race "
                "is mostly unknown (our mask; see limitations). pacific_islander "
                "has no "
                "rows in 2000-2007, multiracial none in 2000-2007 and 2009 (not "
                "recorded on case reports)."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "short_description": "Congenital syphilis cases per 100,000 live births",
            "null_meaning": _rate_null_meaning(
                codes[KEY_METRIC], f["no_births_masked"], race_masked[KEY_METRIC]
            ),
            "description": (
                "OASIS's congenital syphilis rate: cases per 100,000 live births "
                f"of the place, year and group ({COUNT} x 100,000 / {BIRTHS}, "
                "reproduced on every row whose births are known; male and female "
                "rows per 100,000 births of that sex). Combine several places or "
                f"years as SUM({COUNT}) * 100000 / SUM({BIRTHS}) over rows where "
                "both are published, never for a single row (a withheld rate "
                "stays withheld); never add or average it across rows. 0 where "
                f"there were no cases. Georgia {EXPECTED_YEARS[-1]}: "
                f"{GA_2023[KEY_METRIC]} ({GA_2023[COUNT]} cases, "
                f"{GA_2023[BIRTHS]:,} births). The highest, "
                f"{top[KEY_METRIC]:,.1f} (county {top['county_fips']}, "
                f"{top['demographic']}, {top['year']}: {top[COUNT]} cases, "
                f"{top[BIRTHS]:,} births), is preserved as published: a rate on "
                "few births."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "metric_component": "numerator",
            "null_meaning": _std.count_null_meaning(
                codes[COUNT],
                race_unknown_null=f["race_unknown_null_rows"],
                masks=[
                    (
                        "the race groups' counts where race or ethnicity is "
                        "unknown for more than 20% of the place-year's cases "
                        "(where a count is hidden, surely so on OASIS's whole race "
                        "x ethnicity table; it can hide a published 0; see "
                        "limitations)",
                        race_masked[COUNT],
                    )
                ],
                reasons=COUNT_CODE_REASONS,
            ),
            "description": (
                "New congenital syphilis cases of the place and group reported "
                "to DPH. OASIS never publishes a county count of 1-4. NULL is "
                "OASIS's suppression (never a hidden 0), race_unknown's rule, or "
                "on a race group our race mask, which can hide a 0 (see "
                "null_meaning). race_unknown is our subtraction from OASIS's "
                f"counts. Georgia {EXPECTED_YEARS[-1]}: {GA_2023[COUNT]}."
            ),
        },
        {
            "name": BIRTHS,
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "null_meaning": (
                "NULL on male and female rows (OASIS publishes no births by sex), "
                "on race_unknown rows (our residual of cases only), and on the "
                "race groups where the mother's race or ethnicity is unknown for "
                "more than 20% of the place-year's live births (our mask, "
                f"{race_masked[BIRTHS]:,} rows, all seven groups together; the "
                "county-years the births topic masks; see limitations)."
            ),
            "description": (
                "Live births of the place and group in the same calendar year "
                "(OASIS's births module; the race groups by the mother's race "
                "and ethnicity), the rate's denominator. Births to mothers of "
                "unknown race are in all only, so the race groups' births add up "
                "to less than all's. 0 where the group had no births, whose rate "
                "is then NULL; NULL on the race groups where the mother's race is "
                "mostly unknown (our mask), whose rate is then NULL too. Georgia "
                f"{EXPECTED_YEARS[-1]}: {GA_2023[BIRTHS]:,}."
            ),
        },
    ]


# =============================================================================
# 5. Quality checks (§15b)
# =============================================================================

_RATE = f"{KEY_METRIC} IS NOT NULL"
_UNRECORDED_SQL = " OR ".join(
    f"(demographic = '{d}' AND year IN ({', '.join(str(y) for y in years)}))"
    for d, years in _std.UNRECORDED.items()
)
_NO_BIRTHS_SQL = ", ".join(f"'{d}'" for d in LAYOUT.no_denominator)
_KNOWN_SQL = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
# Decision 10: per place-year, the case and births totals the mask reads.
_SHARES_SQL = (
    "SELECT year, county_fips, "
    f"MAX(CASE WHEN demographic = 'all' THEN {COUNT} END) AS c_all, "
    f"MAX(CASE WHEN demographic = 'race_unknown' THEN {COUNT} END) AS c_unknown, "
    f"MAX(CASE WHEN demographic = 'all' THEN {BIRTHS} END) AS b_all, "
    f"SUM(CASE WHEN demographic IN ({_KNOWN_SQL}) THEN {BIRTHS} END) AS b_known "
    "FROM {object} GROUP BY year, county_fips"
)
# The births share from gold misses the dropped groups' births in their
# unrecorded years (decision 7), so the checks read it outside those years.
_UNRECORDED_YEARS = ", ".join(
    str(y) for y in sorted({y for ys in _std.UNRECORDED.values() for y in ys})
)
# The two halves of the race mask, testable where their shares are published:
# the case share where race_unknown is (elsewhere OASIS hides a count and the
# bound is the transform's), the births share where every race group's births
# are (masked place-years have none).
_CASE_MASKED_SQL = (
    f"(t.c_all > 0 AND t.c_unknown > {rt.UNKNOWN_RACE_SHARE_MAX} * t.c_all)"
)
_BIRTHS_OVER_SQL = (
    f"(t.b_all > 0 AND t.year NOT IN ({_UNRECORDED_YEARS}) AND "
    f"t.b_all - t.b_known > {rt.UNKNOWN_RACE_SHARE_MAX} * t.b_all)"
)
_JOIN_SHARES = (
    "FROM {object} f JOIN (" + _SHARES_SQL + ") t ON f.year = t.year AND "
    "f.county_fips IS NOT DISTINCT FROM t.county_fips"
)


def _sum_check(name: str, col: str, parts: list[str], description: str, *, exact: bool):
    """``col`` of ``parts`` (demographics) vs the ``all`` row: never above it,
    and (``exact``) equal wherever all of them are published."""
    in_list = ", ".join(f"'{p}'" for p in parts)
    # Exact: wherever every part present is published (a dropped group had
    # no case, so the rest still add up).
    cond = (
        "parts IS NOT NULL AND nulls = 0 AND total <> parts"
        if exact
        else ("COALESCE(parts, 0) > total")
    )
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, "
            f"MAX(CASE WHEN demographic = 'all' THEN {col} END) AS total, "
            f"SUM(CASE WHEN demographic IN ({in_list}) THEN {col} END) AS parts, "
            f"COUNT(CASE WHEN demographic IN ({in_list}) THEN 1 END) AS n, "
            f"COUNT(CASE WHEN demographic IN ({in_list}) AND {col} IS NULL "
            "THEN 1 END) AS nulls FROM {object} GROUP BY year, county_fips) "
            f"WHERE total IS NOT NULL AND {cond}"
        ),
        "mustBe": 0,
    }


def _check(name: str, description: str, where: str, dimension="consistency") -> dict:
    return {
        "name": name,
        "description": description,
        "dimension": dimension,
        "query": f"SELECT COUNT(*) FROM {{object}} WHERE {where}",
        "mustBe": 0,
    }


def race_mask_list_checks(
    masked: dict[str, list[tuple[int, str | None]]],
) -> list[dict]:
    """Decision 10 both ways on gold, each half's masked place-years listed
    in the query: the case share is measured on OASIS's whole tables (gold
    holds no race_unknown where the share is bounded), and the births share
    on births gold lacks in the unrecorded years."""
    cases, births = masked["cases"], masked["births"]
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    join = (
        f"FROM {{object}} f LEFT JOIN {_std.place_years_sql(cases)} ON "
        f"{_std.LISTED_JOIN}"
    )
    known = f"f.demographic IN ({groups})"
    hidden_bound = {
        "name": "race_group_cases_hidden_outside_the_mask_fit_all",
        "description": (
            "Outside the case half of the race mask a race group's count is "
            "NULL only where OASIS hides it, so it is at least 1: per place and "
            "year, the race groups' published cases (race_unknown's included) "
            "plus one per hidden race group never exceed all's, and where a "
            "county's all is hidden on 100 or more births (1-4 cases) they are "
            "at most 4."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT f.year, f.county_fips, "
            f"MAX(CASE WHEN f.demographic = 'all' THEN f.{COUNT} END) AS a, "
            f"MAX(CASE WHEN f.demographic = 'all' THEN f.{BIRTHS} END) AS b, "
            f"COALESCE(SUM(CASE WHEN {known} OR f.demographic = "
            f"'{rt.RACE_UNKNOWN}' THEN f.{COUNT} END), 0) AS s, "
            f"COUNT(CASE WHEN {known} AND f.{COUNT} IS NULL THEN 1 END) AS h "
            f"{join} WHERE m.y IS NULL GROUP BY f.year, f.county_fips) "
            "WHERE (a IS NOT NULL AND s + h > a) OR (a IS NULL AND "
            "county_fips IS NOT NULL AND b >= 100 AND s + h > 4)"
        ),
        "mustBe": 0,
    }
    return [
        hidden_bound,
        *_std.race_mask_checks(
            cases,
            listed="masked",
            columns=CASE_MASK_COLUMNS,
            count=COUNT,
            names=(
                "race_group_cases_null_in_case_masked_place_years",
                "race_group_cases_null_elsewhere_only_where_oasis_hides_one",
            ),
            descriptions=(
                "No race group's case count or rate in the "
                f"{len(cases):,} place-years listed here, whose cases are "
                "surely more than 20% of unknown race or ethnicity (the case "
                "half of our race mask; the run measures the share on OASIS's "
                "whole tables, which gold does not hold).",
                "Outside the case half of the race mask, a race group's count "
                "is NULL only where OASIS hides it (1-4 cases in a county, or a "
                "case on fewer than 100 births): race_unknown, which subtracts "
                "it, is then NULL for the same place and year.",
            ),
        ),
        *_std.race_mask_checks(
            births,
            listed="masked",
            columns=BIRTHS_MASK_COLUMNS,
            count=BIRTHS,
            hidden_by_oasis=False,
            names=(
                "race_group_births_null_in_births_masked_place_years",
                "race_group_births_null_only_in_births_masked_place_years",
            ),
            descriptions=(
                "No race group's num_births or rate in the "
                f"{len(births):,} place-years listed here, where the mother's "
                "race is unknown for more than 20% of the live births (the "
                "births half of our race mask; the births topic's county-years).",
                "A race group's num_births is NULL only in those place-years "
                "(OASIS publishes every births count).",
            ),
        ),
    ]


def quality_checks(masked: dict[str, list[tuple[int, str | None]]]) -> list[dict]:
    known = list(rt.KNOWN_RACE_GROUPS)
    return [
        _check(
            "rate_is_cases_over_births",
            f"{KEY_METRIC} = {COUNT} x 100,000 / {BIRTHS} wherever both are "
            "published (the metric_component pair); a published rate always has "
            "a published count.",
            f"{_RATE} AND ({COUNT} IS NULL OR ({BIRTHS} IS NOT NULL AND "
            f"({BIRTHS} <= 0 OR ABS({KEY_METRIC} - {COUNT} * 100000.0 / {BIRTHS}) "
            f"> 1e-6 * GREATEST(1, {KEY_METRIC}))))",
            "accuracy",
        ),
        _check(
            "rate_withheld_on_1_to_4_cases",
            "OASIS withholds rates on 1-4 cases: NULL.",
            f"{COUNT} BETWEEN 1 AND 4 AND {_RATE}",
        ),
        _check(
            "no_rate_where_count_hidden",
            "A hidden (NULL) count has no rate either.",
            f"{COUNT} IS NULL AND {_RATE}",
        ),
        _check(
            "zero_cases_zero_rate",
            "A group with no cases has a rate of 0 where published; NULL where "
            "it has no births (no_rate_without_births) or the race mask NULLs "
            "its births.",
            f"{COUNT} = 0 AND COALESCE({KEY_METRIC}, 0) <> 0",
        ),
        _check(
            "no_rate_without_births",
            f"No rate where the place and group had no live births ({BIRTHS} 0): "
            "OASIS shows 0 there, which is undefined (our mask).",
            f"{BIRTHS} = 0 AND {_RATE}",
        ),
        _check(
            "no_county_count_of_1_to_4",
            "OASIS never publishes a county count of 1-4 (NULL here). "
            "race_unknown can be 1-4: it is given wherever the counts it "
            "subtracts are published, and OASIS's own table gives the same "
            "figure.",
            f"county_fips IS NOT NULL AND demographic <> 'race_unknown' AND "
            f"{COUNT} BETWEEN 1 AND 4",
        ),
        _check(
            "no_published_case_on_fewer_than_100_births",
            "OASIS hides the count of a group with fewer than 100 live births "
            "that has a case (NA4), at every level.",
            f"{COUNT} > 0 AND {BIRTHS} < 100",
        ),
        {
            "name": "georgia_counts_published",
            "description": (
                "Georgia's counts are always published, outside race_unknown "
                "and the case half of the race mask."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) {_JOIN_SHARES} WHERE f.county_fips IS NULL AND "
                f"f.demographic <> 'race_unknown' AND f.{COUNT} IS NULL AND NOT "
                f"(f.demographic IN ({_KNOWN_SQL}) AND {_CASE_MASKED_SQL})"
            ),
            "mustBe": 0,
        },
        {
            "name": "race_group_cases_masked_where_cases_mostly_unknown",
            "description": (
                "No race group's count or rate where race or ethnicity is "
                "unknown for more than 20% of the place-year's cases (the case "
                "half of our race mask; tested where race_unknown is published)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) {_JOIN_SHARES} WHERE {_CASE_MASKED_SQL} AND "
                f"f.demographic IN ({_KNOWN_SQL}) AND (f.{COUNT} IS NOT NULL OR "
                f"f.{KEY_METRIC} IS NOT NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "race_group_births_masked_where_mothers_race_mostly_unknown",
            "description": (
                "Where the race groups' births are published, the mother's race "
                "is unknown for at most 20% of the place-year's live births (the "
                "births half of our race mask NULLs them above that; tested "
                "outside the years a race group has no rows)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) {_JOIN_SHARES} WHERE {_BIRTHS_OVER_SQL} AND "
                f"f.demographic IN ({_KNOWN_SQL}) AND f.{BIRTHS} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        *race_mask_list_checks(masked),
        {
            "name": "race_group_births_masked_together",
            "description": (
                "The race mask NULLs the births of all seven race groups of a "
                "place-year together, or none."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, "
                f"COUNT(CASE WHEN demographic IN ({_KNOWN_SQL}) AND {BIRTHS} IS "
                "NULL THEN 1 END) AS masked, "
                f"COUNT(CASE WHEN demographic IN ({_KNOWN_SQL}) THEN 1 END) AS n "
                "FROM {object} GROUP BY year, county_fips) "
                "WHERE masked > 0 AND masked < n"
            ),
            "mustBe": 0,
        },
        {
            "name": "no_case_place_years_keep_every_count",
            "description": (
                "A place-year with no case has no case share, so every row keeps "
                "its count (an exact 0): neither OASIS nor the race mask hides it."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) {_JOIN_SHARES} WHERE t.c_all = 0 AND "
                f"f.{COUNT} IS NULL"
            ),
            "mustBe": 0,
        },
        _check(
            "rate_null_where_births_null",
            "The rate is NULL wherever num_births is (race_unknown and the race "
            "mask's births half); male and female rows keep OASIS's rate per "
            "births of that sex, which OASIS publishes no count of.",
            f"demographic NOT IN ('male', 'female') AND {BIRTHS} IS NULL AND {_RATE}",
        ),
        _check(
            "unrecorded_race_groups_dropped",
            "pacific_islander has no rows in 2000-2007 and multiracial none in "
            "2000-2007 and 2009 (not recorded on case reports).",
            f"{_UNRECORDED_SQL}",
        ),
        _check(
            "race_unknown_has_no_births_or_rate",
            "race_unknown is a count only: no births, no rate.",
            f"demographic = 'race_unknown' AND ({BIRTHS} IS NOT NULL OR {_RATE})",
        ),
        _check(
            "births_null_on_race_unknown_and_sex_never_on_all",
            f"{BIRTHS} is NULL on race_unknown, male and female rows (no "
            "published births) and never on all; a race group's is NULL only "
            "under the race mask (race_group_births_masked_together).",
            f"(demographic IN ({_NO_BIRTHS_SQL}) AND {BIRTHS} IS NOT NULL) OR "
            f"(demographic = 'all' AND {BIRTHS} IS NULL)",
            "completeness",
        ),
        _check(
            "georgia_births_published",
            "Georgia's births are published for all and every race group "
            "(the mother's race is never more than 20% unknown statewide).",
            f"county_fips IS NULL AND demographic NOT IN ({_NO_BIRTHS_SQL}) AND "
            f"{BIRTHS} IS NULL",
            "completeness",
        ),
        _sum_check(
            "race_groups_add_to_all",
            COUNT,
            [*known, rt.RACE_UNKNOWN],
            "The seven race groups plus race_unknown add up to all wherever all "
            "eight are published.",
            exact=True,
        ),
        _sum_check(
            "race_groups_never_exceed_all",
            COUNT,
            [*known, rt.RACE_UNKNOWN],
            "The race groups' published cases never exceed all's.",
            exact=False,
        ),
        _sum_check(
            "sexes_never_exceed_all",
            COUNT,
            list(SEX_GROUPS),
            "male + female never exceed all (cases of unknown sex are the rest).",
            exact=False,
        ),
        _sum_check(
            "race_group_births_never_exceed_all",
            BIRTHS,
            known,
            "The race groups' births never exceed all's (births to mothers of "
            "unknown race are in all only).",
            exact=False,
        ),
        {
            "name": "counties_within_georgia",
            "description": (
                "County cases, plus one for each hidden county count of the "
                "all and sex rows (each is 1-4 or a case on fewer than 100 "
                "births; a race group's NULL may be the race mask, so it counts "
                "0), never exceed Georgia's, and equal it where no county count "
                "is NULL (race_unknown aside)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, demographic, "
                f"MAX(CASE WHEN county_fips IS NULL THEN {COUNT} END) AS state, "
                f"SUM(CASE WHEN county_fips IS NOT NULL THEN COALESCE({COUNT}, "
                "CASE WHEN demographic IN ('all', 'male', 'female') THEN 1 ELSE 0 "
                "END) END) AS counties, "
                f"COUNT(CASE WHEN county_fips IS NOT NULL AND {COUNT} IS NULL "
                "THEN 1 END) AS hidden FROM {object} WHERE demographic <> "
                "'race_unknown' GROUP BY year, demographic) "
                "WHERE state IS NOT NULL AND (counties > state OR "
                "(hidden = 0 AND counties <> state))"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_births_within_georgia",
            "description": (
                "County births add up to Georgia's for all, and for each race "
                "group wherever no county's births are masked; where some are "
                "(the race mask), the published counties' births fall short of "
                "Georgia's, so a pooled race-group rate over counties leaves "
                "those counties out."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, demographic, "
                f"MAX(CASE WHEN county_fips IS NULL THEN {BIRTHS} END) AS state, "
                f"SUM(CASE WHEN county_fips IS NOT NULL THEN {BIRTHS} END) "
                "AS counties, "
                f"COUNT(CASE WHEN county_fips IS NOT NULL AND {BIRTHS} IS NULL "
                "THEN 1 END) AS masked FROM {object} WHERE demographic NOT IN "
                f"({_NO_BIRTHS_SQL}) GROUP BY year, demographic) "
                "WHERE state IS NULL OR counties IS NULL OR counties > state OR "
                "(masked = 0 AND state <> counties) OR "
                "(demographic = 'all' AND masked > 0)"
            ),
            "mustBe": 0,
        },
        {
            "name": "full_grid_every_year",
            "description": (
                f"Every year has {NUM_PLACES} places x {len(rt.DEMOGRAPHICS)} "
                "groups, less the unrecorded race groups' dropped rows: "
                f"{min(ROWS_BY_YEAR.values()):,} to {max(ROWS_BY_YEAR.values()):,} "
                "rows a year."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS n FROM {object} "
                "GROUP BY year) WHERE n <> CASE year "
                + " ".join(f"WHEN {y} THEN {n}" for y, n in ROWS_BY_YEAR.items())
                + " ELSE -1 END"
            ),
            "mustBe": 0,
        },
        _check(
            "tract_geoid_always_null",
            "State and county rows only.",
            "tract_geoid IS NOT NULL",
        ),
        _check(
            "year_from_2000", "No health topic goes back before 2000.", "year < 2000"
        ),
    ]


def emit_contract(
    codes: dict[str, dict[str, int]],
    f: dict,
    manifest,
    masked: dict[str, list[tuple[int, str | None]]],
) -> None:
    """Emit the ODCS contract for the gold this run just wrote (``masked``:
    each half of the race mask's place-years)."""
    limitations = limitations_text(f)
    cut = _truncate_at_sentence(limitations, 500)
    missing = [n for n in LIMITATIONS_CUT_NEEDLES if n not in cut]
    if missing:
        raise ValueError(f"limitations: {missing} fall outside Data Talk's cut")
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(),
        title=TITLE,
        summary=SUMMARY,
        columns=column_specs(codes, f, manifest),
        source=(
            f"{rt.SOURCE}, Sexually Transmitted Diseases (STD), Congenital "
            "Syphilis, from case reports to DPH; live births: OASIS births module"
        ),
        source_url=_std.SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations,
        usage=USAGE,
        quality_checks=quality_checks(masked),
        # OASIS hides counts (1-4 in counties, groups under 100 births) and
        # rates: NULL means hidden, masked or not computable; a 0 count is a
        # real zero (OASIS's null cell; county zeros are shown).
        suppressed_to_null=True,
        zero_is_real=True,
        pooled_min_count=rt.pooled_min_count("cases"),
        search_aliases={
            "en": [
                "syphilis in babies",
                "newborn syphilis",
                "mother-to-baby syphilis",
                "syphilis at birth",
                "births with syphilis",
                "syphilis during pregnancy",
                "prenatal syphilis",
                "infant syphilis",
                "maternal syphilis",
                "STI newborns",
            ],
            "es": [
                "sífilis en bebés",
                "sífilis neonatal",
                "sífilis madre a hijo",
                "sífilis al nacer",
                "sífilis durante el embarazo",
                "sífilis prenatal",
                "sífilis materna",
                "nacimientos con sífilis",
                "ITS en recién nacidos",
                "sífilis infantil",
            ],
        },
    )


# =============================================================================
# 6. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    topic = rt.RateTopic(
        module=_std.MODULE, bronze_dir=BRONZE_DIR, measures=MEASURES, causes=None
    )
    years = rt.check_bronze_years(topic, EXPECTED_YEARS)
    capture = Capture()
    dropped: dict[str, int] = {}

    def drop(year: int, frame: pl.DataFrame) -> pl.DataFrame:
        # Decision 7: the unrecorded race groups' rows (every count 0).
        return _std.apply_drops(frame, year, DROPS, COUNT, manifest, dropped)

    combined, codes = _std.build_gold(
        years,
        LAYOUT,
        LABELS,
        manifest,
        population=capture.read_births,
        on_year=capture,
        drop=drop,
    )
    manifest.add_note("rows_dropped", dropped)
    # Checked on the rows as OASIS publishes them, before the race mask: the
    # count codes against births (decision 5), the sex rates (4), the
    # no-births mask's totals (6), the drops' evidence (7) and the pins.
    capture_codes = check_count_codes(combined, capture)
    sex_checks = check_sex_rates(combined)
    no_births = check_no_births_mask(combined, manifest)
    race_unknown = race_unknown_facts(combined)
    manifest.add_note(
        "unrecorded_race_groups_evidence",
        {"georgia_sti_total_zero": _std.check_unrecorded_evidence(capture.sti_totals)},
    )
    _std.assert_pins(combined, PINS, LAYOUT)
    birth_break = check_birth_break(capture)
    lone = hidden_lone_county(combined)
    combined, mask, masked = mask_unknown_race(combined, capture, manifest)
    del capture
    check_count_nulls(combined, manifest, codes, race_unknown["null_rows"])
    f = facts(
        combined,
        manifest,
        capture_codes,
        sex_checks,
        no_births,
        race_unknown,
        lone,
        mask,
        dropped,
        birth_break,
    )

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "demographic"])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    _std.export_by_year(combined, GOLD_DIR, LAYOUT, years)
    manifest.write(GOLD_DIR)

    emit_contract(codes, f, manifest, masked)

    rows = combined.height
    del combined
    gc.collect()
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {rows:,} rows")


if __name__ == "__main__":
    main()

"""Transform OASIS Births into births.

Live births to Georgia-resident mothers, by the mother's county of residence,
Georgia and its 159 counties, 2000-2025: OASIS's birth rate per 1,000 females
(key metric), its general fertility rate per 1,000 women 15-44, the number of
births and OASIS's female population aged 15-44; overall, by the mother's race
and ethnicity (platform race groups) and by the mother's age.

Bronze: the shared directories ``data/bronze/health/oasis/dtt_birth`` (the
Births module's GetData responses; this topic reads the ``none``,
``race-eth`` and ``mage`` requests, one response each a year) and
``data/bronze/health/oasis/dtt_population`` (the Population module's
``age-sex`` response for the female populations and its ``none`` /
``race-eth`` / ``sex`` responses for each group's residents).
``topic-status.yaml`` lists both in this topic's own ``bronze:`` field; the
sibling births topics keep the shared ``&id007`` anchor. Reading, the summary
cross-checks, the one-way breakdowns, the race mapping and residual, the
mother's age list, the populations, the no-residents mask, finishing and the
shared prose are the births helper ``src/etl/health/oasis/_births.py``
(written with this topic, for the sibling births topics), which uses the
rate-topic helper's reader and race mapping; this file supplies the
measures, the rate decisions, pins and prose.

Measure-family verdict (§2a; the bronze report's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 1, "live birth"): births, the birth rate
and the general fertility rate measure the same event (a live birth); the
female population 15-44 is the fertility rate's denominator. Birth outcomes,
prenatal care, tobacco use, breastfeeding and the low-priority
characteristics are other families (their own topics or bronze only); payer
rows go to ``births_by_payer``.

Key metric (§4c): ``birth_rate_per_1k_females`` (``rate_per_population``),
OASIS's Birth Rate: births per 1,000 females of the same ages, which on an
all-ages row means females aged 10-55 and on a mother's age row the females
of that age group (OASIS's definitions page, checked below). It is the only
rate valid on every row: the general fertility rate (births per 1,000
women 15-44, the standard national measure) exists only on all-ages rows
(decision 3), so as the key metric it would leave every mother's age row
without one. **No ``metric_component``** (the task brief: a component only
for a plain ratio of published counts): the birth rate's denominators are
not published (females 10-55 and 45-55 include age 55, which the population
module's five-year bands cannot give, and the module has no female
population by race). ``pooled_rates`` declares
``general_fertility_rate_per_1k`` = ``num_births`` / ``num_females_15_44``
(x 1,000), proved on every row that carries both (decision 4).

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (pinned:
   ``_births.EXPECTED_YEARS``). 2025 was added to OASIS on 2026-04-30
   (catalog A2); OASIS marks no year provisional.
2. **Rows.** Georgia (OASIS's own ``Georgia`` row) and its 159 counties x
   one-way breakdowns: ``demographic`` (``all``, the seven platform race
   groups from the race x ethnicity cross, ``race_unknown`` = all minus those
   seven) with ``mother_age = 'all'``, and ``mother_age`` (OASIS's ten groups,
   ``all`` the total) with ``demographic = 'all'``; never crossed (OASIS's
   requests never cross them). 160 x 18 = 2,880 rows a year. The race x
   ethnicity ``All x All`` row and ``All Mothers Reproductive`` row equal the
   ``none`` request on every measure (checked) and are dropped; summary rows
   are cross-checks only. The mother's age groups add up to ``all`` in every
   place and year, and so do the race groups with ``race_unknown`` wherever
   decision 8's mask leaves them published (checked; quality checks).
   Counties add up to Georgia on every row but a race group's in the masked
   county-years.
3. **The general fertility rate on mother's age rows is not carried.** OASIS
   divides an age group's births by all of the place's women 15-44 there (the
   same denominator as the total; checked on every published cell, every
   year), so it is the group's share of the fertility rate, not a rate of the
   group, as with OASIS's payer and SES "rates". NULL on those rows (a manifest
   note counts the cells), with a ``null_meaning``.
4. **Denominators, proved.** ``num_females_15_44`` is OASIS's population
   module (female rows 15-17 through 40-44 summed) on the all-ages totals
   (``demographic = 'all'``, ``mother_age = 'all'``) only: births x 1,000 /
   it reproduces every published fertility rate there (the run stops
   otherwise). The birth rate of the age groups 10-14 through 40-44 is
   reproduced exactly by the female population of the group; for 45-55 and
   all ages the denominator includes age 55, and the implied denominator is
   checked to lie between the five-year bounds (45-54 / 10-54 and 45-59 /
   10-59). Race rows have no population column: the module publishes no
   female population by race, so their rates are OASIS's, unproved, and do
   not pool.
5. **Cell codes.** OASIS never codes a birth count (the run stops
   otherwise). Rate codes become NULL with a ``null_meaning`` worded from the
   codes present: ``-5`` on 1-4 births; ``-2`` births to a group with no
   females of the ages in OASIS's population; ``-3`` births exceed those
   females (small groups). ``null`` is zero: a group with no births has
   rates of 0 where it has residents.
5a. **No rate on no residents** (the rate topics' decision 7, decided by
   Shane 2026-10-28 for every OASIS rate topic): where a race group has no
   residents in the place at all (OASIS's population module, all ages and
   both sexes) OASIS shows rates of 0, which are undefined. Both rates are
   NULL there (``_births.mask_no_residents``), the births (0) kept, each
   column and year recorded as a masked-value event. A group with residents
   but no females of the rate's ages cannot be told from the module (it has
   no female population by race), so OASIS's 0 stays there (said in
   ``limitations``). Rows with births and no residents keep OASIS's own
   ``-2`` (counted on the manifest note ``no_residents_rows_with_births``).
   Every mother's age group has females in every place and year (checked),
   so the mask never touches those rows.
5b. **No rate on no residents of the rates' ages** (Shane, 2026-10-29: "OASIS
   rates on groups with no residents are NULL, not 0"; the pregnancies'
   decision 5b, ``_births.mask_no_residents_10_59``): where a race group has
   residents but nobody of either sex aged 10-59 (the population module's
   ``age-race-eth`` response), it has no females of the rates' ages, so
   OASIS's 0 is undefined. Both rates NULL there, the births (0) kept, each
   column and year a masked-value event (195 cells each).
6. **Pinned probe values** (catalog A2 and the 2025 OASIS response): Georgia
   2025 125,143 births, birth rate 35.8, fertility rate 53.4; Fulton 2025
   10,932 births; Georgia 2025 births to mothers 15-17 and 18-19. The race
   recording break's figures (``_births.RACE_BREAK_PINS``) are pinned too.
7. **The 2007-2008 race recording break is caveated, not masked**: the
   series reproduce OASIS, but multiracial births jump from 648 (2006) to
   6,961 (2008) while white and native_american births drop, and births of
   unknown race (non-Hispanic) appear 2008-2016 (``race_unknown``).
   Counties break harder and longer (data-review-claude Fix 1): 84
   county-years of 2000-2012 have over 25% of births of unknown race or
   ethnicity (up to 78%; Catoosa, Dade and Walker; Tift and nearby counties
   from 2007), and Sumter, Walton and Macon's Hispanic births spike in
   2008-2009 (fertility rates of 954.5 and 960 per 1,000). Data Talk's cut
   says to compare race groups from 2010 for Georgia and 2013 for counties;
   the county figures are computed from gold and pinned
   (``_births.RACE_BREAK_PINS``, ``_births.HISPANIC_SPIKE_GFR``), checked
   before decision 8's mask.
8. **Race rows where race is mostly unknown** (Shane, 2026-10-29, decision 3
   of the health gold decisions; ``_rate_topic``'s shared mask): where
   race_unknown is more than 20% of a place-year's births (``mother_age =
   'all'``), every race group's births and both rates for that place and year
   are NULL; the row, the all, mother's age and race_unknown rows are kept.
   97 place-years (2000-2012, 19 counties; never Georgia), 679 race-group
   rows. Recorded on the manifest; a quality check enforces it, and its
   converse (num_births NULL only there, data-review-claude Fix 3) bounds the
   NULLs; the race groups' add-up and county checks skip masked groups, and
   ``race_group_counties_bounded_by_georgia`` bounds the county sums they
   skip (2026-10-30 round 2). The limitations sentence is this topic's own:
   births has no sex rows, so the rows kept are the all, mother's age and
   race_unknown rows. The county race break's bridge to the mask (``The
   county-years among them ...``) became ``_births.RACE_MASKED_NOTE``, every
   births topic's (round 2); its figures are OASIS's, pinned before the
   mask. 97 is pinned (``_births.RACE_MASK_PLACE_YEARS``): infant and fetal
   deaths mask their births by the same share and stop unless theirs match.

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
(CSV/XLS/XLSX) does not read. Each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is exactly rows x
measures (and checks the module's repeated copy against the first), so no row
can be lost silently; ``decode_file`` also stops on a missing measure or a
negative value left after decoding. Rows per response are on the manifest
(``files_processed``), and every decoded row not carried to gold is recorded
as filtered with its reason.

Dedup tie-break: a documented no-op. Each (year, place, demographic,
mother_age) is built once; ``sort_col`` = ``num_births`` would keep the
published count if a key ever repeated, and the collision guard runs first
(``_births.finish_year``).

§4b masks: decisions 5a and 5b, and decision 8's quality mask. Counts are
whole numbers >= 0; rates >= 0 and, by OASIS's own ``-3`` rule, at most 1,000;
nothing else is impossible on its scale. Extreme-but-conceivable values (small
groups' rates near 1,000, the multiracial rates of 2007-2009) are preserved as
published; the highest is on the manifest note ``prose_facts``, and each
column's description says the maximum is the race break (the run stops
otherwise).

Quality checks authored (§15b): fertility rate = births / females 15-44 x
1,000 wherever both are published; rates NULL on 1-4 births; zero births ->
rates 0 or NULL; the birth rate never above the fertility rate on all-ages
rows (data-review-claude Fix 2); rates at most 1,000; the totals always
carry both rates; race_unknown has no rate; no fertility rate on mother's age rows;
num_females_15_44 exactly on the totals; never crossed; race groups add to
all; mother's ages add to all; counties' births and females add to
Georgia's (a race group's county births bounded where the race mask NULLs
some); the race mask and its converse (num_births NULL only on the
masked race groups); the full grid every year; tract_geoid NULL; year >= 2000.

Reviews of 2026-10-30 (fix pass): data-review-codex Fix 1 (drop the
``pooled_rates`` declaration: its consumers ignore the x 1,000) is not a
transform fix; the platform branch ``fix-weighted-rate-scale`` (merged
before serving) gives pooled rates their scale, so the declaration stays.

Usage:
    uv run python -m src.etl.health.oasis.births.transform
"""

from __future__ import annotations

import gc
import logging
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _births as bh
from src.etl.health.oasis import _rate_topic as rt
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "births"
BRONZE_DIR = bh.BIRTH_DIR
GOLD_DIR = Path("data/gold/health/births")
GEO = bh.GEO
CODE = bh.CODE

EXPECTED_YEARS = bh.EXPECTED_YEARS
YEARS_TEXT = bh.YEARS_TEXT

COUNT = bh.BIRTHS_COL
KEY_METRIC = "birth_rate_per_1k_females"
GFR = "general_fertility_rate_per_1k"
FEMALES = "num_females_15_44"
RATES = (KEY_METRIC, GFR)
PER = 1_000

# OASIS measure -> gold column (the projection read from bronze).
MEASURES = {
    bh.BIRTHS_MEASURE: COUNT,
    "Birth Rate": KEY_METRIC,
    "General Fertility Rate": GFR,
}

# =============================================================================
# 2. Gold schema
# =============================================================================

NATURAL_KEYS = ["year", "county_fips", "tract_geoid", "demographic", bh.MOTHER_AGE_COL]
METRIC_COLUMNS = [KEY_METRIC, GFR, COUNT, FEMALES]
STANDARD_COLUMNS = [*NATURAL_KEYS, *METRIC_COLUMNS, "detail_level"]
TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "demographic": pl.Utf8,
    bh.MOTHER_AGE_COL: pl.Utf8,
    KEY_METRIC: pl.Float64,
    GFR: pl.Float64,
    COUNT: pl.Int64,
    FEMALES: pl.Int64,
    "detail_level": pl.Utf8,
}
LAYOUT = bh.Layout(
    natural_keys=tuple(NATURAL_KEYS),
    metric_columns=tuple(METRIC_COLUMNS),
    target_types=TARGET_TYPES,
    # Tie-break (a no-op: each key is built once): the published count wins.
    sort_col=COUNT,
)
NUM_PLACES = 160  # Georgia + 159 counties
ROWS_PER_YEAR = NUM_PLACES * (len(bh.DEMOGRAPHICS) + len(bh.AGE_GROUPS))

FULTON = "13121"
# Probe values (catalog A2; the 2025 OASIS response) and the race break: a
# re-pull that moves one stops the run. Rates compare at 0.1.
PINS = [
    bh.state_pin(2025, **{COUNT: 125_143, KEY_METRIC: 35.8, GFR: 53.4}),
    {"county_fips": FULTON, "year": 2025, COUNT: 10_932, KEY_METRIC: 29.7, GFR: 42.5},
    bh.state_pin(
        2025, mother_age="15_17", **{COUNT: 1_353, KEY_METRIC: 6.2, GFR: None}
    ),
    bh.state_pin(
        2025, mother_age="18_19", **{COUNT: 4_178, KEY_METRIC: 27.6, GFR: None}
    ),
    bh.state_pin(2000, **{COUNT: 132_286, KEY_METRIC: 47.1, GFR: 69.4}),
    bh.state_pin(2007, **{COUNT: 150_804}),
    *bh.RACE_BREAK_PINS,
    # The 2008 Hispanic spike's fertility rates (the race break prose).
    *(
        {"county_fips": fips, "year": 2008, "demographic": "hispanic", GFR: rate}
        for fips, rate in bh.HISPANIC_SPIKE_GFR.items()
    ),
]

GFR_ON_AGE_ROWS_NOTE = "general_fertility_rate_on_mother_age_rows_not_carried"
# Decision 5b: rows with births and nobody aged 10-59 (``_births``' mask).
NO_AGES_EVENTS_NOTE = "no_residents_10_59_rows_with_births"
# Decision 8 (Shane, 2026-10-29): the race groups' counts and rates of a
# place-year whose births are more than 20% race_unknown are NULL.
RACE_MASK_COLUMNS = (KEY_METRIC, GFR, COUNT)

# =============================================================================
# 3. One year
# =============================================================================


def _females_long(fem: pl.DataFrame) -> pl.DataFrame:
    """``Geography``, ``band``, ``females`` (one row per place and band)."""
    return fem.unpivot(
        index=GEO, variable_name="band", value_name="females"
    ).with_columns(pl.col("band").str.strip_prefix("females_"))


def drop_gfr_on_age_rows(frame: pl.DataFrame, fem: pl.DataFrame, where: str):
    """Decision 3: prove OASIS's fertility rate on a mother's age row divides
    the group's births by all of the place's women 15-44, then NULL it (and
    its code). Returns the frame and the published cells dropped."""
    ages = frame.filter(pl.col(bh.MOTHER_AGE_COL) != "all").join(
        fem.select(GEO, "females_15_44"), on=GEO, how="left"
    )
    calc = pl.col(COUNT) * PER / pl.col("females_15_44")
    bad = ages.filter(
        pl.col(GFR).is_not_null()
        & ((calc - pl.col(GFR)).abs() > 1e-6 * pl.max_horizontal(1.0, pl.col(GFR)))
    )
    if bad.height:
        raise ValueError(
            f"{where}: fertility rate on mother's age rows is not the group's births "
            f"over all women 15-44 on {bad.height} rows: {bad.head(5)}"
        )
    dropped = int(ages[GFR].is_not_null().sum())
    on_age = pl.col(bh.MOTHER_AGE_COL) != "all"
    frame = frame.with_columns(
        pl.when(on_age).then(None).otherwise(pl.col(GFR)).alias(GFR),
        pl.when(on_age).then(None).otherwise(pl.col(GFR + CODE)).alias(GFR + CODE),
    )
    return frame, dropped


def prove_birth_rate(
    frame: pl.DataFrame, fem: pl.DataFrame, where: str
) -> dict[str, int]:
    """Decision 4, the birth rate: exact for the age groups 10-14 ... 40-44
    (births x 1,000 / the group's females), and within the five-year bounds
    for 45-55 and the all-ages total (their denominators include age 55).
    Stops otherwise; returns the rows checked per kind."""
    long = _females_long(fem)
    published = frame.filter(
        (pl.col("demographic") == "all") & pl.col(KEY_METRIC).is_not_null()
    )
    exact = published.filter(pl.col(bh.MOTHER_AGE_COL).is_in(bh.EXACT_BANDS)).join(
        long, left_on=[GEO, bh.MOTHER_AGE_COL], right_on=[GEO, "band"], how="left"
    )
    calc = pl.col(COUNT) * PER / pl.col("females")
    bad = exact.filter(
        pl.col("females").is_null()
        | (
            (calc - pl.col(KEY_METRIC)).abs()
            > 1e-6 * pl.max_horizontal(1.0, pl.col(KEY_METRIC))
        )
    )
    if bad.height:
        raise ValueError(f"{where}: age-group birth rate not reproduced: {bad.head(5)}")
    bounded = 0
    for age, (low, high) in {
        "45_55": ("45_54", "45_59"),
        "all": ("10_54", "10_59"),
    }.items():
        rows = published.filter(
            (pl.col(bh.MOTHER_AGE_COL) == age) & (pl.col(COUNT) > 0)
        ).join(fem.select(GEO, f"females_{low}", f"females_{high}"), on=GEO, how="left")
        implied = pl.col(COUNT) * PER / pl.col(KEY_METRIC)
        # Implied denominators carry OASIS's float rounding: 0.5 person slack.
        out = rows.filter(
            (implied < pl.col(f"females_{low}") - 0.5)
            | (implied > pl.col(f"females_{high}") + 0.5)
        )
        if out.height:
            raise ValueError(
                f"{where}: birth rate denominator for {age} outside "
                f"[{low}, {high}] females: {out.head(5)}"
            )
        bounded += rows.height
    return {"exact": exact.height, "bounded": bounded}


def add_females_15_44(
    frame: pl.DataFrame, fem: pl.DataFrame, where: str
) -> pl.DataFrame:
    """``num_females_15_44`` on the all-ages totals only, proved as the
    fertility rate's denominator on every one (decision 4); the totals always
    carry both rates."""
    totals = (pl.col("demographic") == "all") & (pl.col(bh.MOTHER_AGE_COL) == "all")
    frame = frame.join(
        fem.select(GEO, "females_15_44"), on=GEO, how="left"
    ).with_columns(
        pl.when(totals).then(pl.col("females_15_44")).otherwise(None).alias(FEMALES)
    )
    rows = frame.filter(totals)
    calc = pl.col(COUNT) * PER / pl.col(FEMALES)
    bad = rows.filter(
        pl.col(FEMALES).is_null()
        | (pl.col(FEMALES) <= 0)
        | pl.col(GFR).is_null()
        | pl.col(KEY_METRIC).is_null()
        | ((calc - pl.col(GFR)).abs() > 1e-6 * pl.max_horizontal(1.0, pl.col(GFR)))
    )
    if bad.height:
        raise ValueError(
            f"{where}: fertility rate not births / females 15-44: {bad.head(5)}"
        )
    return frame.drop("females_15_44")


def build_year(
    year: int, manifest: TransformManifest, rules, checks: dict[str, int], notes: dict
) -> tuple[pl.DataFrame, bh.BirthYearCounts]:
    """One year's rows at the gold grain (``Geography`` still a name)."""
    where = f"births {year}"
    frame, counts = bh.build_one_way_year(
        year, MEASURES, [COUNT], manifest, checks, rules
    )
    fem = bh.read_female_population(year, checks)
    bh.check_age_groups_have_females(fem, where)
    frame, dropped = drop_gfr_on_age_rows(frame, fem, where)
    notes.setdefault(GFR_ON_AGE_ROWS_NOTE, {})[str(year)] = dropped
    for kind, n in prove_birth_rate(frame, fem, where).items():
        checks[f"birth_rate_denominator_{kind}"] = (
            checks.get(f"birth_rate_denominator_{kind}", 0) + n
        )
    frame = add_females_15_44(frame, fem, where)
    checks["fertility_rate_reproduced"] = checks.get(
        "fertility_rate_reproduced", 0
    ) + int(frame[FEMALES].is_not_null().sum())
    # Decision 5a: a race group with no residents at all in the place.
    frame = frame.join(
        bh.read_group_population(year, checks), on=[GEO, "demographic"], how="left"
    )
    frame, masked, with_births = bh.mask_no_residents(
        frame, COUNT, RATES, "group_population", where
    )
    bh.record_no_residents_mask(manifest, year, masked, with_births)
    # Decision 5b: a group with residents but nobody of the rates' ages.
    frame = frame.join(
        bh.read_group_population_10_59(year, checks),
        on=[GEO, "demographic"],
        how="left",
    )
    frame, masked_ages, with_births_ages = bh.mask_no_residents_10_59(
        frame, COUNT, RATES, where
    )
    bh.record_no_ages_mask(
        manifest, year, masked_ages, with_births_ages, NO_AGES_EVENTS_NOTE
    )
    return frame.drop("group_population", bh.POP_10_59), counts


def finish_year(frame: pl.DataFrame, tally: bh.CodeTally) -> pl.DataFrame:
    """Counts whole and never coded (OASIS publishes every birth count: the
    residual and prose rely on it), codes tallied and dropped, then gold."""
    fraction = frame.filter(pl.col(COUNT) != pl.col(COUNT).round(0))
    coded = frame.filter(pl.col(COUNT + CODE).is_not_null()).height
    if fraction.height or coded or frame[COUNT].null_count():
        raise ValueError(
            f"{coded} coded / {frame[COUNT].null_count()} NULL / {fraction.height} "
            f"fractional {COUNT}: the prose says OASIS publishes every count."
        )
    tally.add(frame)
    frame = frame.drop([c + CODE for c in MEASURES.values()]).with_columns(
        pl.col(COUNT).cast(pl.Int64)
    )
    return bh.finish_year(frame, LAYOUT)


def build_gold(years, manifest: TransformManifest):
    """Every year read, checked and finished before the next."""
    rules = rt.page_rules(BRONZE_DIR, bh.MODULE)
    fips = bh.county_fips_map()
    checks: dict[str, int] = {}
    notes: dict = {}
    tally = bh.CodeTally(RATES)
    unknown_race: dict[int, int] = {}
    parts = []
    for year in years:
        frame, counts = build_year(year, manifest, rules, checks, notes)
        unknown_race[year] = counts.unknown_race_births
        frame, skipped = rt.attach_geography(frame, fips)
        frame = frame.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        bh.record_year(manifest, year, counts, list(MEASURES), skipped)
        part = finish_year(frame, tally)
        logger.info(
            f"{year}: {part.height:,} rows ({counts.bronze_rows:,} decoded rows)"
        )
        parts.append(part)
    # The race break prose names the years with births of unknown race.
    bh.check_unknown_race_years(unknown_race)
    manifest.add_note("georgia_births_of_unknown_race", unknown_race)
    manifest.add_note("summary_row_checks", checks)
    for key, value in notes.items():
        manifest.add_note(key, value)
    codes = tally.record(manifest)
    return pl.concat(parts, how="vertical"), codes


def mask_race(
    gold: pl.DataFrame, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict]:
    """Decision 8: the unknown share is race_unknown / all births of the
    place-year (``mother_age = 'all'``); above 20% every race group's births
    and rates are NULL (rows kept; all, mother's age and race_unknown rows
    untouched). Recorded on the manifest; returns gold and the facts."""
    shares = rt.unknown_race_shares(
        gold, count=COUNT, total=pl.col(bh.MOTHER_AGE_COL) == "all"
    )
    gold, over, cells = rt.mask_unknown_race(gold, shares, columns=RACE_MASK_COLUMNS)
    rt.record_unknown_race_mask(manifest, over, cells)
    return gold, race_mask_facts(over, cells)


def race_mask_facts(over: pl.DataFrame, cells: dict[str, dict[int, int]]) -> dict:
    """Masked place-years by year (Georgia among them or not) and cells."""
    by_year = dict(over.group_by("year").len().sort("year").iter_rows())
    return {
        "place_years": over.height,
        "place_years_by_year": {str(y): n for y, n in by_year.items()},
        "georgia_years": sorted(
            over.filter(pl.col("county_fips").is_null())["year"].to_list()
        ),
        "first_year": min(by_year) if by_year else None,
        "last_year": max(by_year) if by_year else None,
        "counties": over["county_fips"].drop_nulls().n_unique(),
        "share_max": float(over["unknown_share"].max()) if over.height else None,
        "cells": {c: sum(v.values()) for c, v in cells.items()},
        "cells_by_year": {
            c: {str(y): n for y, n in v.items()} for c, v in cells.items()
        },
    }


# =============================================================================
# 4. Facts quoted in the prose
# =============================================================================


def no_ages_masked(manifest: TransformManifest) -> dict[str, int]:
    """Cells NULLed by ``_births.mask_no_residents_10_59`` per rate column."""
    out = dict.fromkeys(RATES, 0)
    for event in manifest.masked_values:
        if event["reason"] == bh.NO_AGES_REASON and event["column"] in out:
            out[event["column"]] += int(event["count"])
    return out


def facts(gold: pl.DataFrame, manifest: TransformManifest, race_mask: dict) -> dict:
    """Data-derived figures the prose quotes (on the masked gold; the pins
    hold OASIS's figures and are checked before the race mask), checked and
    put on the manifest."""
    masked = bh.no_residents_masked(manifest, RATES)
    masked_ages = no_ages_masked(manifest)
    published = gold.filter(
        (pl.col(COUNT) > 0) & (pl.col("demographic") != rt.RACE_UNKNOWN)
    )
    top = (
        gold.filter(pl.col(bh.MOTHER_AGE_COL) == "all")
        .sort(KEY_METRIC, descending=True, nulls_last=True)
        .row(0, named=True)
    )
    # The race break prose quotes the highest rate as a multiracial figure
    # of the break years.
    if top["demographic"] != "multiracial" or not 2007 <= top["year"] <= 2009:
        raise ValueError(f"highest {KEY_METRIC} is no longer the race break's: {top}")
    top_gfr = gold.sort(GFR, descending=True, nulls_last=True).row(0, named=True)
    # Both descriptions quote their maximum as the 2007-2009 race recording
    # break (data-review-claude Fix 1); stop if that stops being true.
    if not 2007 <= top_gfr["year"] <= 2009:
        raise ValueError(f"highest {GFR} is no longer the race break's: {top_gfr}")
    state = gold.filter(pl.col("county_fips").is_null())
    teen = state.filter(pl.col(bh.MOTHER_AGE_COL).is_in(["15_17", "18_19"]))
    gfr_dropped = manifest.notes[GFR_ON_AGE_ROWS_NOTE]
    out = {
        "nonzero_rows": published.height,
        "nonzero_rows_without_rate": published[KEY_METRIC].null_count(),
        "no_residents_masked": masked,
        "no_ages_masked": masked_ages,
        "race_mask": race_mask,
        "no_residents_masked_by_demographic": dict(
            sorted(
                gold.filter(
                    (pl.col(COUNT) == 0)
                    & pl.col(KEY_METRIC).is_null()
                    & (pl.col("demographic") != rt.RACE_UNKNOWN)
                )
                .group_by("demographic")
                .len()
                .iter_rows()
            )
        ),
        "gfr_on_age_rows_dropped": sum(gfr_dropped.values()),
        "teen_births_2025": dict(
            teen.filter(pl.col("year") == 2025)
            .select(bh.MOTHER_AGE_COL, COUNT)
            .iter_rows()
        ),
        "georgia_females_15_44_2025": state.filter(
            (pl.col("year") == 2025)
            & (pl.col("demographic") == "all")
            & (pl.col(bh.MOTHER_AGE_COL) == "all")
        )[FEMALES].item(),
        **bh.race_break_facts(gold),
        "race_masked_rows": gold.filter(pl.col(COUNT).is_null()).height,
        "highest_key_metric": {
            k: top[k] for k in ("year", "county_fips", "demographic", KEY_METRIC, COUNT)
        },
        "highest_fertility_rate": {
            k: top_gfr[k] for k in ("year", "county_fips", "demographic", GFR, COUNT)
        },
    }
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Births (Georgia OASIS)"
SUMMARY = (
    "Live births, birth rate and general fertility rate by the mother's race and "
    f"ethnicity and age, Georgia and its counties, {YEARS_TEXT} (DPH OASIS)."
)


def description_text() -> str:
    return (
        "Live births to Georgia-resident mothers, by the mother's county of "
        f"residence, Georgia and each of its 159 counties, {YEARS_TEXT}, overall, "
        "by the mother's race and ethnicity and by the mother's age (never "
        "crossed), from Georgia DPH's OASIS: OASIS's birth rate per 1,000 females "
        "(key metric: females aged 10-55, or of the row's age group), its general "
        "fertility rate per 1,000 women 15-44 (all-ages rows), the number of births "
        "and the female population 15-44. Use it for birth counts, fertility "
        "trends, and births by race and by mother's age, including teen births "
        "(15_17 and 18_19). The Census Bureau's estimated births "
        "(census/estimated_births) cover July-June years, per 1,000 residents: "
        "a different count and rate. Birth outcomes, prenatal care, tobacco use, "
        "breastfeeding and payer come from the same OASIS records in other topics."
    )


def check_limitations_cut(limitations: str) -> None:
    """Stop unless what Data Talk reads of ``limitations``
    (``_truncate_at_sentence`` at 500 characters, cut at the last full stop)
    still ends with the race-break sentence and its mask."""
    from src.datatalk.answerer import _truncate_at_sentence

    if "lack race (our mask)." not in _truncate_at_sentence(limitations, 500):
        raise ValueError(
            "limitations: the race-break sentence falls outside Data Talk's cut"
        )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    without = f["nonzero_rows_without_rate"] / f["nonzero_rows"]
    # The masked note is the helper's default (bh.RACE_MASKED_NOTE), this
    # topic's sentence made every births topic's (2026-10-30 round 2).
    race_break = bh.race_break_prose(
        f, top=f["highest_key_metric"], rate_col=KEY_METRIC
    )
    return (
        "Live births to Georgia-resident mothers by county of residence. "
        f"{KEY_METRIC} is births per 1,000 females aged 10-55 (or the row's "
        "age group), not per 1,000 residents (unlike census/estimated_births). "
        f"{GFR} (per 1,000 women 15-44) is the standard "
        "measure. Rates are NULL on 1-4 births. Race groups break in "
        "2007-2008 (recording, our reading): compare them from "
        f"{bh.RACE_SETTLED_FROM} (Georgia) or {bh.RACE_COUNTY_SETTLED_FROM} "
        "(counties); NULL where over 20% of a place-year's births lack race (our "
        "mask). "
        f"{bh.SCOPE_SENTENCE} {bh.ONE_WAY_SENTENCE} {bh.SUPPRESSION_SENTENCE} "
        f"{without:.0%} of rows with at least one birth have no birth rate, mostly "
        "1-4 births in small counties and groups. A race group with no residents "
        "in a county has no rate (NULL; OASIS shows 0, our mask), and neither "
        "has one whose residents include nobody aged 10-59 (our mask: no "
        "females of the rates' ages); one with residents of those ages but no "
        "females 10-55 keeps OASIS's 0, which the population module cannot tell "
        f"apart (it has no female population by race). {race_mask_sentence(f)} "
        f"{race_break} "
        f"{bh.RACE_SENTENCE} "
        f"{bh.MOTHER_AGE_SENTENCE} The 45_55 group and the all-ages birth rate "
        "include mothers and females aged 55. OASIS's fertility rate on a "
        "mother's age row divides that group's births by all women 15-44 (the "
        "total's denominator), so it is not carried there. "
        f"{FEMALES} is OASIS's population module (females 15-44) on the "
        f"all-ages totals only; num_births x 1,000 / {FEMALES} reproduces every "
        "fertility rate there. Race rows have no population: OASIS's rates are "
        "kept as published and do not pool. "
        f"{EXPECTED_YEARS[-1]}, the newest year, was added to OASIS on "
        f"{bh.NEWEST_YEAR_ADDED}; OASIS marks no year provisional. "
        f"{add_up_sentence(f)} {bh.NOT_SERVED_SENTENCE} Birth outcomes, prenatal care, "
        "tobacco use, breastfeeding and payer are other topics. tract_geoid is "
        "always NULL."
    )


def usage_text(f: dict) -> str:
    m = f["race_mask"]
    return (
        f"Compare places, race groups or mother's ages with {KEY_METRIC} (per "
        "1,000 females of the row's ages); never add or average it across rows. "
        f"For the standard fertility measure use {GFR} on mother_age = 'all' rows. "
        "Pin demographic = 'all' and mother_age = 'all' for totals; the two are "
        "never crossed, so filter one and leave the other at 'all'. Births add up "
        "across counties and across mother's ages on every row, and across the "
        "race groups (with race_unknown), except that a race group's births are "
        f"NULL in the {m['place_years']:,} county-years ({m['first_year']}-"
        f"{m['last_year']}) where over 20% of births lack race: a race group's "
        "SUM across counties skips them and falls short of Georgia's row there. "
        f"To combine places, SUM(num_births) * 1000 / SUM({FEMALES}) over all-ages "
        f"totals is their fertility rate (pooled_rates), equal to {GFR} on a "
        "single row; race groups do not pool (no population). Read directly with "
        "DuckDB over Parquet."
    )


def add_up_sentence(f: dict) -> str:
    """Where births add up, and where decision 8 breaks it (data-review-claude
    Fix 2)."""
    m = f["race_mask"]
    return (
        "Counties add up to Georgia, and the mother's ages and the race groups "
        "(with race_unknown) to all, except a race group's births in the "
        f"{m['place_years']:,} county-years ({m['first_year']}-{m['last_year']}) "
        "our race mask NULLs: there a race group's counties fall short of "
        "Georgia's row, and the race groups of all."
    )


# Decision 8's limitations sentence: ``rt.UNKNOWN_RACE_SENTENCE`` names the
# sex rows among those kept, but births has none (data-review-claude Fix 2).
RACE_MASK_SENTENCE = (
    "Where race or ethnicity is unknown for more than 20% of a place-year's "
    "births (race_unknown / all), the race groups' births and rates for that "
    "place and year are NULL (our mask, OASIS's own 20% threshold for missing "
    "items): each group's count would miss its share of the unknowns, so its "
    "rate runs low and its trend follows the recording, not the group. The "
    "all, mother's age and race_unknown rows are kept, so the unknown share "
    "stays visible."
)


def race_mask_sentence(f: dict) -> str:
    """Decision 8 in ``limitations`` (this topic's sentence, with its count)."""
    m = f["race_mask"]
    return (
        RACE_MASK_SENTENCE
        + f" That covers {m['place_years']:,} place-years ({m['first_year']}-"
        f"{m['last_year']}, {m['counties']} counties"
        + (f"; Georgia in {_years(m['georgia_years'])}" if m["georgia_years"] else "")
        + f"; {m['cells'][COUNT]:,} race-group rows)."
    )


def race_mask_meaning(f: dict) -> str:
    """Decision 8 in a column's ``null_meaning``."""
    return (
        " NULL on every race group's row of a place-year whose births are more "
        "than 20% race_unknown (our mask; "
        f"{f['race_mask']['place_years']:,} place-years): their counts miss "
        "the unknowns, so their rates run low."
    )


def _years(years: list[int]) -> str:
    """Runs of consecutive years: 2000-2007 and 2012."""
    runs: list[list[int]] = []
    for y in sorted(years):
        if runs and y == runs[-1][-1] + 1:
            runs[-1].append(y)
        else:
            runs.append([y])
    parts = [f"{r[0]}-{r[-1]}" if len(r) > 1 else str(r[0]) for r in runs]
    return ", ".join(parts[:-1]) + f" and {parts[-1]}" if len(parts) > 1 else parts[0]


def rate_null_meaning(codes: dict[str, int], masked: int, extra: str = "") -> str:
    """``null_meaning`` of a rate column from the codes present."""
    text = rt.rate_null_meaning(
        codes, adjusted=False, residual=None, event="births", no_population=masked
    )
    return text + " Never recompute a withheld rate from the counts." + extra


def column_specs(codes: dict[str, dict[str, int]], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    top = f["highest_key_metric"]
    tg = f["highest_fertility_rate"]
    masked = f["no_residents_masked"]
    no_ages = (
        " NULL where a race group's residents include nobody aged 10-59 (our "
        "mask: no females of the rate's ages; OASIS shows 0; "
        f"{f['no_ages_masked'][KEY_METRIC]:,} rows)."
    )
    race_mask = race_mask_meaning(f)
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
        {
            "name": "demographic",
            "type": "string",
            "nullable": False,
            "example": "all",
            "description": (
                "The mother's race and ethnicity: all; hispanic (any race) and "
                "non-Hispanic white, black, asian, native_american (American "
                "Indian or Alaska Native), pacific_islander (Native Hawaiian or "
                "Other Pacific Islander) and multiracial, plus race_unknown (our "
                "calculation: all minus those seven; unknown ethnicity, or "
                "non-Hispanic of unknown race). The race groups add up to all "
                "except where our race mask NULLs them (over 20% of a "
                "county-year's births of unknown race, 2000-2012). A race "
                "group's row has mother_age = 'all' (never crossed)."
            ),
        },
        {
            "name": bh.MOTHER_AGE_COL,
            "type": "string",
            "nullable": False,
            "example": "all",
            "short_description": "Mother's age group at the birth",
            "description": (
                "The mother's age at the birth, OASIS's groups: all, 10_14, "
                "15_17, 18_19, 20_24, 25_29, 30_34, 35_39, 40_44 and 45_55 (to "
                "55 inclusive). The groups add up to all. A mother's age row has "
                "demographic = 'all' (never crossed). Teen births are 15_17 plus "
                "18_19 (OASIS publishes no 15-19 rate)."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "short_description": (
                "Births per 1,000 females (aged 10-55, or of the row's age group)"
            ),
            "null_meaning": rate_null_meaning(
                codes[KEY_METRIC], masked[KEY_METRIC], extra=no_ages + race_mask
            ),
            "description": (
                "OASIS's birth rate: births per 1,000 females of the same ages "
                "in the place and group. On a mother_age = 'all' row the "
                "females are aged 10-55 (so it is not the general fertility "
                "rate, nor births per 1,000 residents); on a mother's age row, "
                "the females of that age group (the age-specific birth rate: "
                "15_17 and 18_19 give the teen rates). Race rows divide by the "
                "group's females 10-55. Never add or average it across rows. 0 "
                "where the group had no births; NULL where a race group has no "
                "residents in the place. Georgia 2025: 35.8 (125,143 births); "
                "15_17: 6.2. The highest, "
                f"{top[KEY_METRIC]:,.1f} ({top['demographic']}, county "
                f"{top['county_fips']}, {top['year']}: {top[COUNT]:,} births), is "
                "preserved as published: it is the 2007-2008 race recording break "
                "(see limitations), not a small group's rate. Race-group rates "
                "of counties run far low where many births have no recorded race "
                f"(through {f['county_unknown_last_year']}; see limitations); above "
                "20% they are NULL (our mask)."
            ),
        },
        {
            "name": GFR,
            "type": "float64",
            "unit": "rate_per_population",
            "null_meaning": rate_null_meaning(
                codes[GFR],
                masked[GFR],
                extra=(
                    " Always NULL on mother's age rows: OASIS's figure there "
                    "divides the group's births by all women 15-44 of the place "
                    f"(not a rate of the group; {f['gfr_on_age_rows_dropped']:,} "
                    "published cells not carried)."
                )
                + no_ages
                + race_mask,
            ),
            "description": (
                "OASIS's general fertility rate: births to mothers of any age per "
                "1,000 women aged 15-44 in the place and group, the standard "
                "national fertility measure; all-ages rows only. On the totals "
                f"it equals num_births x 1,000 / {FEMALES}; combine places as "
                f"SUM(num_births) * 1000 / SUM({FEMALES}). Race rows divide by "
                "the group's women 15-44 (not published here, so they do not "
                "pool). Georgia 2025: 53.4. The highest, "
                f"{tg[GFR]:,.1f} ({tg['demographic']}, county {tg['county_fips']}, "
                f"{tg['year']}: {tg[COUNT]:,} births), is preserved as published: "
                "the 2008 Hispanic spike of the race recording break (see "
                "limitations)."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            # Decision 8 NULLs race groups' counts.
            "nullable": True,
            "null_meaning": race_mask.strip()
            + " The all, mother's age and race_unknown rows always carry it.",
            "description": (
                "Live births to mothers resident in the place, in the group. "
                "OASIS publishes every count, however small. race_unknown is our "
                "subtraction from OASIS's counts. Georgia 2025: 125,143."
            ),
        },
        {
            "name": FEMALES,
            "type": "int64",
            "unit": "count",
            "null_meaning": (
                "Present only on the all-ages totals (demographic = 'all', "
                "mother_age = 'all'): OASIS's population module has no female "
                "population by race, and the fertility rate is not carried on "
                "mother's age rows."
            ),
            "description": (
                "OASIS's female population aged 15-44 in the place (its "
                "population module: Census Bureau estimates as OASIS publishes "
                f"them), the denominator of {GFR}. Counties add up to Georgia. "
                f"Georgia 2025: {f['georgia_females_15_44_2025']:,}."
            ),
        },
    ]


# =============================================================================
# 6. Quality checks (§15b)
# =============================================================================


def _partition_check(
    name: str, part_col: str, parts: list[str], other: str, description: str
) -> dict:
    """Births of ``parts`` (values of ``part_col``, the other breakdown at
    'all') add up to the total row's births, where every part is published
    (the race mask NULLs race groups)."""
    in_list = ", ".join(f"'{p}'" for p in parts)
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, "
            f"SUM(CASE WHEN {part_col} = 'all' THEN {COUNT} END) AS total, "
            f"SUM(CASE WHEN {part_col} IN ({in_list}) THEN {COUNT} END) AS parts, "
            f"COUNT(CASE WHEN {part_col} IN ({in_list}) THEN 1 END) AS n, "
            f"COUNT(CASE WHEN {part_col} IN ({in_list}) THEN {COUNT} END) AS k "
            f"FROM {{object}} WHERE {other} = 'all' GROUP BY year, county_fips) "
            f"WHERE n <> {len(parts)} OR (k = n AND (total IS NULL OR parts IS "
            "NULL OR total <> parts))"
        ),
        "mustBe": 0,
    }


def _counties_add_up(name: str, col: str, where: str, description: str) -> dict:
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, demographic, {bh.MOTHER_AGE_COL}, "
            f"SUM(CASE WHEN county_fips IS NULL THEN {col} END) AS state, "
            f"SUM(CASE WHEN county_fips IS NOT NULL THEN {col} END) AS counties, "
            f"COUNT(CASE WHEN county_fips IS NOT NULL THEN {col} END) AS k "
            f"FROM {{object}} WHERE {where} "
            f"GROUP BY year, demographic, {bh.MOTHER_AGE_COL}) "
            "WHERE (k = 159 OR demographic NOT IN "
            f"({', '.join(repr(g) for g in rt.KNOWN_RACE_GROUPS)})) AND (state IS "
            "NULL OR counties IS NULL OR state <> counties)"
        ),
        "mustBe": 0,
    }


def births_null_check() -> dict:
    """Decision 8's converse (data-review-claude Fix 3): num_births is NULL
    only on a race group's row of a place-year the race mask covers."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    return {
        "name": "num_births_null_only_where_race_masked",
        "description": (
            f"{COUNT} is NULL only on a race group's row of a place-year whose "
            "births are more than 20% race_unknown (our mask); OASIS publishes "
            "every other count."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} f LEFT JOIN (SELECT year, county_fips, "
            f"MAX(CASE WHEN demographic = 'all' THEN {COUNT} END) AS t_all, "
            f"MAX(CASE WHEN demographic = '{rt.RACE_UNKNOWN}' THEN {COUNT} END) AS "
            f"t_unknown FROM {{object}} WHERE {bh.MOTHER_AGE_COL} = 'all' GROUP BY "
            "year, county_fips) t ON f.year = t.year AND f.county_fips IS NOT "
            f"DISTINCT FROM t.county_fips WHERE f.{COUNT} IS NULL AND NOT "
            f"(f.demographic IN ({groups}) AND f.{bh.MOTHER_AGE_COL} = 'all' AND "
            "t.t_all > 0 AND t.t_unknown * 5 > t.t_all)"
        ),
        "mustBe": 0,
    }


def quality_checks() -> list[dict]:
    rates = f"({KEY_METRIC} IS NOT NULL OR {GFR} IS NOT NULL)"
    totals = f"demographic = 'all' AND {bh.MOTHER_AGE_COL} = 'all'"
    return [
        {
            "name": "fertility_rate_is_births_over_females_15_44",
            "description": (
                f"{GFR} = {COUNT} / {FEMALES} x 1,000 wherever both are published "
                "(the pooled_rates declaration)."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {GFR} IS NOT NULL AND "
                f"{FEMALES} > 0 AND ABS({GFR} - {COUNT} * 1000.0 / {FEMALES}) > "
                f"1e-6 * GREATEST(1, {GFR})"
            ),
            "mustBe": 0,
        },
        {
            "name": "rates_withheld_on_1_to_4_births",
            "description": "OASIS withholds rates on 1-4 births: both rates NULL.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} BETWEEN 1 AND 4 "
                f"AND {rates}"
            ),
            "mustBe": 0,
        },
        {
            "name": "zero_births_zero_rates",
            "description": (
                "A group with no births has rates of 0 where published (NULL "
                "where it has no residents: our mask)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} = 0 AND "
                f"(COALESCE({KEY_METRIC}, 0) <> 0 OR COALESCE({GFR}, 0) <> 0)"
            ),
            "mustBe": 0,
        },
        {
            "name": "birth_rate_not_above_fertility_rate",
            "description": (
                "On an all-ages row both rates count the same births and the "
                "birth rate's females (10-55) include the fertility rate's "
                f"(15-44), so {KEY_METRIC} never exceeds {GFR} (catches the two "
                "columns swapped)."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {bh.MOTHER_AGE_COL} = 'all' "
                f"AND {KEY_METRIC} > {GFR} + 1e-9"
            ),
            "mustBe": 0,
        },
        {
            "name": "rates_at_most_1000",
            "description": (
                "OASIS codes a rate whose births exceed its females (-3), so no "
                "published rate is above 1,000 per 1,000."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} > 1000 "
                f"OR {GFR} > 1000"
            ),
            "mustBe": 0,
        },
        {
            "name": "totals_carry_both_rates_and_females",
            "description": (
                "Every all-ages total (Georgia and each county) has both rates "
                f"and {FEMALES}."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {totals} AND ({KEY_METRIC} "
                f"IS NULL OR {GFR} IS NULL OR {FEMALES} IS NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "females_15_44_only_on_totals",
            "description": f"{FEMALES} is on the all-ages totals only.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {FEMALES} IS NOT NULL AND "
                f"NOT ({totals})"
            ),
            "mustBe": 0,
        },
        {
            "name": "no_fertility_rate_on_mother_age_rows",
            "description": (
                f"{GFR} is NULL on mother's age rows (OASIS's figure there is not "
                "a rate of the group)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {bh.MOTHER_AGE_COL} <> 'all' "
                f"AND {GFR} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "race_unknown_has_no_rate",
            "description": "race_unknown is a count only: no rate.",
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE demographic = 'race_unknown' "
                f"AND {rates}"
            ),
            "mustBe": 0,
        },
        {
            "name": "demographic_and_mother_age_never_crossed",
            "description": (
                "A row breaks down by the mother's race or her age, never both."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE demographic <> 'all' AND "
                f"{bh.MOTHER_AGE_COL} <> 'all'"
            ),
            "mustBe": 0,
        },
        _partition_check(
            "race_groups_add_to_all",
            "demographic",
            [*rt.KNOWN_RACE_GROUPS, rt.RACE_UNKNOWN],
            bh.MOTHER_AGE_COL,
            "The seven race groups plus race_unknown add up to all (where every "
            "group's births are published: the race mask NULLs them).",
        ),
        rt.unknown_race_check(
            COUNT, list(RACE_MASK_COLUMNS), total_where=f"{bh.MOTHER_AGE_COL} = 'all'"
        ),
        births_null_check(),
        _partition_check(
            "mother_ages_add_to_all",
            bh.MOTHER_AGE_COL,
            list(bh.AGE_GROUPS),
            "demographic",
            "The mother's age groups add up to all.",
        ),
        _counties_add_up(
            "counties_add_to_georgia",
            COUNT,
            "TRUE",
            "County births add up to Georgia's row for every group and age, "
            "except a race group's in the county-years the race mask NULLs "
            "(skipped: race_group_counties_bounded_by_georgia bounds them).",
        ),
        bh.race_counties_bounded_check(
            COUNT,
            name="race_group_counties_bounded_by_georgia",
            description=(
                "For each race group and year: Georgia's births minus the "
                "counties' published births lie between 0 and the masked "
                "counties' births of known race (all minus race_unknown), so "
                "0 where the race mask NULLs no county: there the race groups' "
                "counties add up to Georgia."
            ),
            where=f"{bh.MOTHER_AGE_COL} = 'all'",
        ),
        _counties_add_up(
            "county_females_add_to_georgia",
            FEMALES,
            totals,
            f"County {FEMALES} add up to Georgia's, so the pooled fertility rate of "
            "all counties is Georgia's.",
        ),
        {
            "name": "full_grid_every_year",
            "description": (
                f"Every year has {NUM_PLACES} places x ({len(bh.DEMOGRAPHICS)} groups "
                f"+ {len(bh.AGE_GROUPS)} mother's ages) = {ROWS_PER_YEAR:,} rows."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS n FROM {object} "
                f"GROUP BY year) WHERE n <> {ROWS_PER_YEAR}"
            ),
            "mustBe": 0,
        },
        {
            "name": "tract_geoid_always_null",
            "description": "State and county rows only.",
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": "year_from_2000",
            "description": "No health topic goes back before 2000.",
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE year < 2000",
            "mustBe": 0,
        },
    ]


def emit_contract(codes: dict[str, dict[str, int]], f: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    limitations = limitations_text(f)
    check_limitations_cut(limitations)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(),
        title=TITLE,
        summary=SUMMARY,
        columns=column_specs(codes, f),
        source=(
            f"{bh.SOURCE}; female population: OASIS population module (Census "
            "Bureau estimates as OASIS publishes them)"
        ),
        source_url=bh.SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations,
        usage=usage_text(f),
        quality_checks=quality_checks(),
        # OASIS withholds rates (never counts): NULL means withheld or not
        # computable; a 0 count is a real zero (OASIS's null cell).
        suppressed_to_null=True,
        zero_is_real=True,
        pooled_min_count=rt.pooled_min_count("births"),
        pooled_rates=[{"column": GFR, "numerator": COUNT, "denominator": FEMALES}],
        search_aliases={
            "en": [
                "babies born",
                "birth counts",
                "fertility rate",
                "general fertility",
                "teen births",
                "live births",
                "number of babies",
                "newborns",
                "maternal age",
                "natality",
            ],
            "es": [
                "bebés nacidos",
                "natalidad",
                "tasa de fertilidad",
                "nacimientos de adolescentes",
                "nacidos vivos",
                "recién nacidos",
                "fecundidad",
                "edad materna",
                "número de bebés",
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
    gold, codes = build_gold(years, manifest)
    # The §4b masks (rates on no residents, decisions 5a and 5b) ran per year
    # and are on the manifest; the fertility rate on mother's age rows
    # (decision 3) is not a mask but a value that is not a rate of the group
    # (a note). The pins hold OASIS's figures: checked before our race mask
    # (decision 8).
    bh.assert_pins(gold, PINS, RATES)
    gold, race_mask = mask_race(gold, manifest)
    # The births-share siblings (infant and fetal deaths' births half) pin
    # the same count.
    if race_mask["place_years"] != bh.RACE_MASK_PLACE_YEARS:
        raise ValueError(
            f"race mask: {race_mask['place_years']} place-years, "
            f"_births.RACE_MASK_PLACE_YEARS {bh.RACE_MASK_PLACE_YEARS}"
        )
    f = facts(gold, manifest, race_mask)

    spike_result = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    # num_births is NULL on the race mask's rows (decision 8), bounded by the
    # quality check num_births_null_only_where_race_masked.
    validate_output(gold, required_non_null=["year", "demographic", bh.MOTHER_AGE_COL])

    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    bh.export_by_year(gold, GOLD_DIR, LAYOUT, years)
    manifest.write(GOLD_DIR)

    emit_contract(codes, f)

    rows = gold.height
    del gold
    gc.collect()
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {rows:,} rows")


if __name__ == "__main__":
    main()

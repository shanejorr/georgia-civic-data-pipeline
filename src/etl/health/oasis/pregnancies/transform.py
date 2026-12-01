"""Transform OASIS Pregnancies into pregnancies.

Pregnancies of Georgia-resident women, by county of residence, Georgia and its
159 counties, 2000-2025: OASIS's pregnancy rate per 1,000 females (key
metric) and the number of pregnancies; overall, by the mother's race and
ethnicity (platform race groups) and by the mother's age.

**What a pregnancy is** (OASIS's definitions page, ``DefPregnancy.html``,
read 2026-10-29): "a human conception that results in a live birth, fetal
death or an induced termination of pregnancy"; fetal deaths of all gestational
ages count, ectopic and molar pregnancies do not, and a conception ending in
twins or more is one pregnancy. So the count is live-birth deliveries + fetal
deaths + induced terminations reported to DPH, never births + fetal deaths +
terminations as their own modules count them: the births module counts each
baby and the fetal deaths module only 20+ weeks. This topic publishes the
total only; a termination figure derived by subtraction is not published (the
catalog asks for a deliberate decision first) and ``limitations`` says why
subtracting births is wrong.

Bronze: the shared directories ``data/bronze/health/oasis/dtt_pregnancy``
(the Pregnancies module's GetData responses; the ``none``, ``race-eth`` and
``mage`` requests, one response each a year: the page offers only mother's
age, race and ethnicity) and ``data/bronze/health/oasis/dtt_population`` (the
Population module's ``age-sex`` response for the female populations that
prove the rate, and its ``none`` / ``race-eth`` / ``sex`` responses for each
group's residents, the no-residents mask). ``topic-status.yaml`` lists both
in this topic's ``bronze:`` field.

Shared code: the births helper ``src/etl/health/oasis/_births.py`` (the
one-way reader, given this module as its ``Source``: summary cross-checks,
mother's age mapping and add-up check, the race residual; the county list;
the female and group populations, both no-residents masks, code tally, row
accounting, finishing, export and pins) and the rate-topic helper
``_rate_topic.py`` (decoding, race mapping, geography). This file supplies
what is new for pregnancies: the unknown county, the pregnancy rate's proof,
its race break and prose.

Measure-family verdict (§2a; the bronze report's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 1, "pregnancy"): pregnancies and the
pregnancy rate measure the same event. First and repeat pregnancies (family
2, low priority) stay in bronze; no topic is planned for them.

Key metric (§4c): ``pregnancy_rate_per_1k_females``
(``rate_per_population``), OASIS's Pregnancy Rate: pregnancies per 1,000
females of the same ages, which on an all-ages row means females aged 10-55
and on a mother's age row the females of that age group (OASIS's
definitions; proved below). **No ``metric_component`` and no
``pooled_rates``** (the task brief: no component on a rate whose denominator
is not published; ``pooled_rates`` only where count / a published population
reproduces it): the all-ages and 45-55 denominators include age 55, which the
population module's five-year bands cannot give, and the module has no
female population by race. The count is beside the rate.

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (pinned:
   ``EXPECTED_YEARS``); the module offers 1994 on.
2. **Rows.** Georgia (OASIS's own ``Georgia`` row) and its 159 counties x
   one-way breakdowns: ``demographic`` (``all``, the seven platform race
   groups from the race x ethnicity cross, ``race_unknown`` = all minus those
   seven) with ``mother_age = 'all'``, and ``mother_age`` (OASIS's nine
   groups, ``all`` the total) with ``demographic = 'all'``; never crossed.
   160 x 18 = 2,880 rows a year, 74,880 in all. The race x ethnicity
   ``All x All`` row and the ``All Mothers Reproductive`` row equal the
   ``none`` request on every measure (checked) and are dropped; summary rows
   are cross-checks only. The mother's age groups add up to ``all`` in every
   place and year, and so do the race groups (with ``race_unknown``)
   wherever decision 8's mask leaves them published (checked; quality
   checks).
3. **Unknown Georgia County.** The module's geography list has an ``Unknown
   Georgia County`` row: 0 pregnancies through 2022, then 6,362 (2023),
   5,936 (2024) and 5,632 (2025), pinned (``UNKNOWN_COUNTY_PREGNANCIES``).
   They are in Georgia's row (``County Summary`` = Georgia = the counties +
   the unknown county, checked on every row, race and age included) but in
   no county's, and the row has no FIPS, so it is dropped (a filtered-row
   event names it) and the county rows of 2023-2025 run low against earlier
   years. The Births and Fetal Deaths modules list no such row and their
   counties add up to Georgia (checked in their bronze, 2021-2025,
   2026-10-29; not re-checked by this run, which reads neither), so these
   are neither live births nor fetal deaths of 20+ weeks: induced
   terminations (or earlier fetal deaths) with no county of residence (our
   reading). In 2024-2025 OASIS
   records none of them as Hispanic or of unknown ethnicity (774 Hispanic
   in 2023; pinned), so Georgia's hispanic row of those years may run low
   (said after the cut; a judgment item).
4. **Rate denominators, proved.** The pregnancy rate of the age groups 10-14
   through 40-44 is reproduced exactly by OASIS's female population of the
   group (population module, female rows); for 45-55 and all ages the
   denominator includes age 55, so the implied denominator is checked to lie
   between the five-year bounds (45-54 / 10-54 and 45-59 / 10-59). The run
   stops otherwise. Race rows have no population: the module publishes no
   female population by race, so their rates are OASIS's, unproved, and do
   not pool.
5. **Cell codes.** OASIS never codes a pregnancy count (the run stops
   otherwise). Rate codes become NULL with a ``null_meaning`` worded from the
   codes present: ``-5`` on 1-4 pregnancies (exactly those rows; a quality
   check); ``-2`` pregnancies to a group with no females of the ages in
   OASIS's population; ``-3`` pregnancies exceed those females. ``null`` is
   zero: a group with no pregnancies has a rate of 0 where it has residents.
5a. **No rate on no residents** (decided by Shane 2026-10-28 for every
   OASIS rate topic; ``_births.mask_no_residents``): where a race group has
   no residents in the place at all (OASIS's population module, all ages
   and both sexes) OASIS shows a rate of 0, which is undefined. It is NULL
   there, the count (0) kept, each year recorded as a masked-value event.
   Every mother's age group has females in every place and year (checked).
5b. **No rate on no residents of the rate's ages** (data-review-claude Fix
   1; the same rule applied to the rate's own ages, as YPLL applies it to
   the population under 75): where a group has residents but nobody of
   either sex aged 10-59 (the population module's ``age-race-eth``
   response, ages 10-14 through 55-59 summed), it has no females 10-55, so
   OASIS's rate of 0 is undefined. NULL there, the count (0) kept, recorded
   as its own masked-value event (``_births.NO_AGES_REASON``); the run stops if
   such a row carries a published rate other than 0 or a published rate
   beside a pregnancy. A group with residents of those ages but no females
   10-55 keeps OASIS's 0: bronze holds no female population by race (the
   population requests never cross race with sex), so it cannot be told.
6. **Pinned probe values** (catalog A2 and the 2025 OASIS response):
   Georgia 2025 157,295 pregnancies, rate 45.0; Fulton 2025 15,923, 43.3;
   Georgia 2025's teen groups; Georgia 2000 and the 2007 peak; the unknown
   county; the race recording break (``RACE_BREAK_PINS``).
7. **The 2007-2008 race recording break is caveated, not masked** (as in
   ``births``): multiracial pregnancies jump from 886 (2006) to 7,179 (2008)
   while white and native_american fall; OASIS's ``Unknown`` race appears
   from 2008 and, unlike births (2008-2016 only), stays every year (fetal
   death and termination records). Counties break harder and longer: 82
   county-years of 2000-2012 have over 25% of pregnancies of unknown race or
   ethnicity (Catoosa, Dade and Walker; Tift and nearby counties from 2007),
   and Sumter, Walton and Macon's Hispanic pregnancies spike in 2008-2009.
   Data Talk's cut says to compare race groups from 2010 (Georgia) or 2013
   (counties); the figures are computed from gold and pinned.
8. **Race rows where race is mostly unknown** (Shane, 2026-10-29, decision
   3 of the health gold decisions; the orchestrator's scope ruling of
   2026-10-30: every OASIS topic with race rows, pregnancies by its own
   share): where race_unknown is more than 20% of a place-year's
   pregnancies (``mother_age = 'all'``), every race group's pregnancies and
   rate for that place and year are NULL (``rt.unknown_race_shares`` /
   ``rt.mask_unknown_race``); the row, the all, mother's age and
   race_unknown rows are kept. County-years of 2000-2012 only (counted on
   the manifest; never Georgia). The pins and the race break's facts are
   read before the mask. The break's facts are Georgia's and the all /
   race_unknown rows, which the mask never touches, but its county pins
   include a masked race-group cell (Tift's black pregnancies of 2011, 33),
   checked before the mask and quoted as OASIS's, with the bridge the births
   topic uses: those county-years' race groups are NULL here
   (data-review-claude Fix 1, 2026-10-30 round 2). Every other quoted figure
   is the served gold's. Checks: no race group's figure above the
   threshold, num_pregnancies NULL only there, and the add-up and county
   checks skip masked groups; ``race_group_counties_bounded_by_georgia``
   bounds the county sums they skip (round-2 Fix 2).

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
(CSV/XLS/XLSX) does not read. Each response goes through the shared decoder
(``_dtt.decode`` via ``_rate_topic.decode_file``), which raises unless the
value count is exactly rows x measures, stops on a measure missing from the
request and on a negative value left after decoding, so no row is lost
silently. Rows per response are on the manifest (``files_processed``), and
every decoded row not carried to gold is recorded as filtered with its reason.

Dedup tie-break: a documented no-op. Each (year, place, demographic,
mother_age) is built once; ``sort_col`` = ``num_pregnancies`` would keep the
published count if a key ever repeated, and the collision guard runs first
(``_births.finish_year``).

§4b masks: decisions 5a and 5b, and decision 8's quality mask. Counts are
whole numbers >= 0; rates >= 0 and,
by OASIS's own ``-3`` rule, at most 1,000; nothing else is impossible on its
scale. Extreme-but-conceivable values (a small group's rate of 1,000 where
OASIS's population estimate equals the count, the multiracial rates of 2008)
are preserved as published and named in the column description (the run
stops if they move).

Quality checks authored (§15b): rate NULL on 1-4 pregnancies; zero
pregnancies -> rate 0 or NULL; pregnancies -> never a rate of 0; on the
totals and mother's age rows the rate is NULL only on 1-4 pregnancies
(data-review-claude Fix 2); rate at most 1,000; the totals always carry a
rate; race_unknown has no rate; never crossed; race groups add to all
(where published); mother's ages add to all; the race mask and its converse
(num_pregnancies NULL only on the masked race groups); counties add to
Georgia through 2022 (where every county's is published; a race group's
county sums bounded where the race mask NULLs some) and never exceed it;
from 2023 Georgia minus the counties is the unknown county's count; the
full grid every year; tract_geoid NULL; year >= 2000.

Usage:
    uv run python -m src.etl.health.oasis.pregnancies.transform
"""

from __future__ import annotations

import gc
import json
import logging
from dataclasses import dataclass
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

TOPIC = "pregnancies"
MODULE = "pregnancy"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_pregnancy"
GOLD_DIR = Path("data/gold/health/pregnancies")
GEO = rt.GEO
CODE = rt.CODE
MOTHER_AGE = bh.MOTHER_AGE_COL

# Every year bronze holds from 2000 on (src/etl/health/CLAUDE.md); a new year
# stops the run until the dated prose names it.
EXPECTED_YEARS: tuple[int, ...] = tuple(range(2000, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"

SOURCE = f"{rt.SOURCE}, Pregnancies"
SOURCE_URL = "https://oasis.state.ga.us/dtt/pregnancy"
DEFINITIONS_URL = "https://oasis.state.ga.us/dtt/content/DefPregnancy.html"

COUNT = "num_pregnancies"
KEY_METRIC = "pregnancy_rate_per_1k_females"
RATES = (KEY_METRIC,)
PER = 1_000

# OASIS measure -> gold column (the projection read from bronze). First and
# repeat pregnancies (measure family 2) stay in bronze.
MEASURES = {"Pregnancies": COUNT, "Pregnancy Rate": KEY_METRIC}

# The geography row with no county of residence (decision 3), and the
# pregnancies OASIS places there (all races and ages), pinned: 0 in every
# other year. A re-pull that moves one stops the run.
UNKNOWN_COUNTY = "Unknown Georgia County"
UNKNOWN_COUNTY_PREGNANCIES: dict[int, int] = {2023: 6_362, 2024: 5_936, 2025: 5_632}
UNKNOWN_COUNTY_FROM = min(UNKNOWN_COUNTY_PREGNANCIES)
# Its Hispanic pregnancies (decision 3: none recorded in 2024-2025).
UNKNOWN_COUNTY_HISPANIC: dict[int, int] = {2023: 774, 2024: 0, 2025: 0}

# Decision 5b: the manifest note counting rows with pregnancies and nobody
# aged 10-59 (``_births.mask_no_residents_10_59``).
NO_AGES_EVENTS_NOTE = "no_residents_10_59_rows_with_pregnancies"
# Decision 8: the race groups' count and rate of a place-year whose
# pregnancies are more than 20% race_unknown are NULL.
RACE_MASK_COLUMNS = (KEY_METRIC, COUNT)
RACE_MASK_REASON = (
    "race or ethnicity unknown for more than 20% of the place-year's "
    "pregnancies (race_unknown / all, mother_age 'all'): each known race "
    "group's pregnancies and rate are NULL, row kept; the all, mother's age "
    "and race_unknown rows untouched (our mask)"
)

# =============================================================================
# 2. Gold schema
# =============================================================================

NATURAL_KEYS = ["year", "county_fips", "tract_geoid", "demographic", MOTHER_AGE]
METRIC_COLUMNS = [KEY_METRIC, COUNT]
STANDARD_COLUMNS = [*NATURAL_KEYS, *METRIC_COLUMNS, "detail_level"]
TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "demographic": pl.Utf8,
    MOTHER_AGE: pl.Utf8,
    KEY_METRIC: pl.Float64,
    COUNT: pl.Int64,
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

# The 2007-2008 race recording break, Georgia pregnancies (decision 7).
RACE_BREAK_PREGNANCIES: dict[str, dict[int, int]] = {
    "multiracial": {2006: 886, 2007: 3_606, 2008: 7_179, 2009: 4_422},
    "white": {2007: 75_963, 2008: 66_923},
    "native_american": {2007: 261, 2008: 133},
}
UNKNOWN_RACE_FROM = 2008  # OASIS's Unknown race (non-Hispanic) from here on
RACE_SETTLED_FROM = 2010  # Georgia's race groups are comparable from here
RACE_COUNTY_SETTLED_FROM = 2013  # counties' race groups comparable from here
UNKNOWN_SHARE_FLAG = 0.25  # race_unknown share of pregnancies the prose counts
# The counties with the most such years (the Tennessee border).
BORDER_COUNTIES = {"13047": "Catoosa", "13083": "Dade", "13295": "Walker"}
TIFT, SUMTER, WALTON, MACON = "13277", "13261", "13297", "13193"
# County figures the prose quotes: (county, group) -> {year: pregnancies}.
RACE_BREAK_COUNTY_PREGNANCIES: dict[tuple[str, str], dict[int, int]] = {
    (TIFT, "black"): {2011: 33, 2013: 193},
    (TIFT, rt.RACE_UNKNOWN): {2011: 420},
    (SUMTER, "hispanic"): {2007: 97, 2008: 341, 2009: 291, 2010: 68},
    (WALTON, "hispanic"): {2007: 106, 2008: 376, 2009: 379},
    (MACON, "hispanic"): {2007: 19, 2008: 72},
}
RACE_BREAK_PINS: list[dict] = [
    bh.state_pin(year, group, **{COUNT: n})
    for group, series in RACE_BREAK_PREGNANCIES.items()
    for year, n in series.items()
] + [
    {"county_fips": fips, "year": year, "demographic": group, COUNT: n}
    for (fips, group), series in RACE_BREAK_COUNTY_PREGNANCIES.items()
    for year, n in series.items()
]

# Probe values (catalog A2; the 2025 OASIS response) and the race break: a
# re-pull that moves one stops the run. Rates compare at 0.1.
PINS = [
    bh.state_pin(2025, **{COUNT: 157_295, KEY_METRIC: 45.0}),
    {"county_fips": FULTON, "year": 2025, COUNT: 15_923, KEY_METRIC: 43.3},
    bh.state_pin(2025, mother_age="15_17", **{COUNT: 1_784, KEY_METRIC: 8.1}),
    bh.state_pin(2025, mother_age="18_19", **{COUNT: 5_657, KEY_METRIC: 37.4}),
    bh.state_pin(2000, **{COUNT: 167_963, KEY_METRIC: 59.8}),
    bh.state_pin(2007, **{COUNT: 185_771}),
    bh.state_pin(2022, **{COUNT: 166_965}),
    *RACE_BREAK_PINS,
]

# =============================================================================
# 3. Page lists, geography and bronze years
# =============================================================================


SOURCE_SPEC = bh.Source(
    bronze_dir=BRONZE_DIR,
    module=MODULE,
    geography_file="geographyPregnancy.json",
    not_counties=(UNKNOWN_COUNTY,),
)


def check_page_lists() -> dict[str, list[str]]:
    """Stop unless the page's Mothers Age Groups are the births helper's
    (``_births.MOTHER_AGE_CODES``, in order) and its measures include ours.
    Returns both lists (for the manifest)."""
    ages = bh.check_page_mother_ages(BRONZE_DIR)
    data = BRONZE_DIR / "config" / "data"
    measures = [
        m["value"] for m in json.loads((data / "measurePregnancy.json").read_text())
    ]
    if not set(MEASURES) <= set(measures):
        raise ValueError(f"page measures {measures} lack {sorted(MEASURES)}")
    return {"mother_age_list": ages, "page_measures": measures}


# =============================================================================
# 4. One year at the platform grain (one-way breakdowns)
# =============================================================================


@dataclass
class YearCounts(bh.BirthYearCounts):
    """``_births``' row accounting (its ``unknown_race_births``: Georgia's
    pregnancies of OASIS's Unknown race, every ethnicity) plus the unknown
    county's rows and pregnancies (all, and Hispanic)."""

    unknown_county_rows: int = 0
    unknown_county: int = 0
    unknown_county_hispanic: int = 0


def build_one_way_year(
    year: int, manifest: TransformManifest, checks: dict[str, int], rules
) -> tuple[pl.DataFrame, YearCounts]:
    """One year's rows: ``_births.build_one_way_year`` on this module (the
    ``none`` totals, the race groups and the mother's age groups, never
    crossed, plus ``race_unknown``). Every place, the unknown county
    included; ``Geography`` still a name."""
    frame, counts = bh.build_one_way_year(
        year,
        MEASURES,
        [COUNT],
        manifest,
        checks,
        rules,
        source=SOURCE_SPEC,
        counts=YearCounts(),
    )
    return frame, counts


def drop_unknown_county(
    frame: pl.DataFrame, counts: YearCounts, checks: dict[str, int], where: str
) -> pl.DataFrame:
    """Decision 3: stop unless Georgia = the counties + the unknown county on
    every row (each group and age), then drop the unknown county (no FIPS).
    Its pregnancies (all, Hispanic) go on ``counts``."""
    unknown = frame.filter(pl.col(GEO) == UNKNOWN_COUNTY)
    rest = frame.filter(pl.col(GEO) != UNKNOWN_COUNTY)
    keys = ["demographic", MOTHER_AGE]
    state = rest.filter(pl.col(GEO) == rt.STATE).select(*keys, state=pl.col(COUNT))
    counties = (
        rest.filter(pl.col(GEO) != rt.STATE)
        .group_by(keys)
        .agg(counties=pl.col(COUNT).sum(), places=pl.len())
    )
    joined = state.join(counties, on=keys, how="full", coalesce=True).join(
        unknown.select(*keys, unknown=pl.col(COUNT)), on=keys, how="full", coalesce=True
    )
    bad = joined.filter(
        (pl.col("places") != NUM_PLACES - 1)
        | (pl.col("state") != pl.col("counties") + pl.col("unknown"))
        | pl.any_horizontal(pl.col("state", "counties", "unknown").is_null())
    )
    if bad.height or joined.height != len(bh.DEMOGRAPHICS) + len(bh.AGE_GROUPS):
        raise ValueError(
            f"{where}: Georgia is not the counties plus the unknown county: "
            f"{bad.head(5)}"
        )
    checks["georgia_equals_counties_plus_unknown_county"] = (
        checks.get("georgia_equals_counties_plus_unknown_county", 0) + joined.height
    )
    totals = unknown.filter(pl.col(MOTHER_AGE) == "all")
    counts.unknown_county = int(
        totals.filter(pl.col("demographic") == "all")[COUNT].item()
    )
    counts.unknown_county_hispanic = int(
        totals.filter(pl.col("demographic") == "hispanic")[COUNT].item()
    )
    counts.unknown_county_rows = unknown.height
    return rest


# =============================================================================
# 5. Rates: populations, proof, mask
# =============================================================================


def prove_pregnancy_rate(
    frame: pl.DataFrame, fem: pl.DataFrame, where: str
) -> dict[str, int]:
    """Decision 4: exact for the age groups 10-14 ... 40-44 (pregnancies x
    1,000 / the group's females), and within the five-year bounds for 45-55
    and the all-ages total (their denominators include age 55). Stops
    otherwise; returns the rows checked per kind."""
    long = fem.unpivot(index=GEO, variable_name="band", value_name="females")
    long = long.with_columns(pl.col("band").str.strip_prefix("females_"))
    published = frame.filter(
        (pl.col("demographic") == "all") & pl.col(KEY_METRIC).is_not_null()
    )
    exact = published.filter(pl.col(MOTHER_AGE).is_in(bh.EXACT_BANDS)).join(
        long, left_on=[GEO, MOTHER_AGE], right_on=[GEO, "band"], how="left"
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
        raise ValueError(f"{where}: age-group rate not reproduced: {bad.head(5)}")
    bounded = 0
    for age, (low, high) in {
        "45_55": ("45_54", "45_59"),
        "all": ("10_54", "10_59"),
    }.items():
        rows = published.filter((pl.col(MOTHER_AGE) == age) & (pl.col(COUNT) > 0)).join(
            fem.select(GEO, f"females_{low}", f"females_{high}"), on=GEO, how="left"
        )
        implied = pl.col(COUNT) * PER / pl.col(KEY_METRIC)
        # Implied denominators carry OASIS's float rounding: 0.5 person slack.
        out = rows.filter(
            pl.col(f"females_{low}").is_null()
            | (implied < pl.col(f"females_{low}") - 0.5)
            | (implied > pl.col(f"females_{high}") + 0.5)
        )
        if out.height:
            raise ValueError(
                f"{where}: rate denominator for {age} outside [{low}, {high}] "
                f"females: {out.head(5)}"
            )
        bounded += rows.height
    return {"exact": exact.height, "bounded": bounded}


def build_year(
    year: int, manifest: TransformManifest, rules, checks: dict[str, int]
) -> tuple[pl.DataFrame, YearCounts]:
    """One year's rows at the gold grain (``Geography`` still a name)."""
    where = f"{TOPIC} {year}"
    frame, counts = build_one_way_year(year, manifest, checks, rules)
    frame = drop_unknown_county(frame, counts, checks, where)
    fem = bh.read_female_population(year, checks)
    bh.check_age_groups_have_females(fem, where)
    for kind, n in prove_pregnancy_rate(frame, fem, where).items():
        key = f"pregnancy_rate_denominator_{kind}"
        checks[key] = checks.get(key, 0) + n
    # Decision 5a: a race group with no residents at all in the place.
    frame = frame.join(
        bh.read_group_population(year, checks), on=[GEO, "demographic"], how="left"
    )
    frame, masked, with_events = bh.mask_no_residents(
        frame, COUNT, RATES, "group_population", where
    )
    bh.record_no_residents_mask(manifest, year, masked, with_events)
    # Decision 5b: a group with residents but nobody of the rate's ages.
    frame = frame.join(
        bh.read_group_population_10_59(year, checks),
        on=[GEO, "demographic"],
        how="left",
    )
    frame, masked_ages, with_events_ages = bh.mask_no_residents_10_59(
        frame, COUNT, RATES, where
    )
    bh.record_no_ages_mask(
        manifest, year, masked_ages, with_events_ages, NO_AGES_EVENTS_NOTE
    )
    return frame.drop("group_population", bh.POP_10_59), counts


def record_year(
    manifest: TransformManifest, year: int, counts: YearCounts, skipped: int
) -> None:
    """Row accounting (``_births.record_year``) plus the unknown county."""
    bh.record_year(
        manifest,
        year,
        counts,
        list(MEASURES),
        skipped,
        extra_filtered=[
            (
                counts.unknown_county_rows,
                "unknown_georgia_county_no_fips (pregnancies with no county of "
                "residence; in Georgia's row, checked: Georgia = counties + "
                "unknown county)",
            )
        ],
    )


def finish_year(frame: pl.DataFrame, tally: bh.CodeTally) -> pl.DataFrame:
    """Counts whole and never coded (OASIS publishes every pregnancy count:
    the residual and prose rely on it), codes tallied and dropped, then gold."""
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


def check_year_series(
    unknown_county: dict[int, int],
    unknown_hispanic: dict[int, int],
    unknown_race: dict[int, int],
) -> None:
    """Stop unless the unknown county's pregnancies are the pinned ones (0 in
    every other year), its Hispanic ones too, and Georgia's pregnancies of
    OASIS's Unknown race are above 0 exactly from ``UNKNOWN_RACE_FROM``
    (the prose names all three)."""
    wrong = {
        y: n
        for y, n in unknown_county.items()
        if n != UNKNOWN_COUNTY_PREGNANCIES.get(y, 0)
    }
    wrong_h = {
        y: n
        for y, n in unknown_hispanic.items()
        if y >= UNKNOWN_COUNTY_FROM and n != UNKNOWN_COUNTY_HISPANIC[y]
    }
    wrong_r = {
        y: n for y, n in unknown_race.items() if (n > 0) != (y >= UNKNOWN_RACE_FROM)
    }
    if wrong or wrong_h or wrong_r:
        raise ValueError(
            f"unknown county {wrong} / its Hispanic {wrong_h} / Unknown race "
            f"{wrong_r} moved: update the pins and the prose."
        )


def build_gold(years, manifest: TransformManifest):
    """Every year read, checked and finished before the next."""
    rules = rt.page_rules(BRONZE_DIR, MODULE)
    fips = bh.county_fips_map(SOURCE_SPEC)
    checks: dict[str, int] = {}
    tally = bh.CodeTally(RATES)
    unknown_county: dict[int, int] = {}
    unknown_hispanic: dict[int, int] = {}
    unknown_race: dict[int, int] = {}
    parts = []
    for year in years:
        frame, counts = build_year(year, manifest, rules, checks)
        unknown_county[year] = counts.unknown_county
        unknown_hispanic[year] = counts.unknown_county_hispanic
        unknown_race[year] = counts.unknown_race_births
        frame, skipped = rt.attach_geography(frame, fips)
        frame = frame.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        record_year(manifest, year, counts, skipped)
        part = finish_year(frame, tally)
        logger.info(
            f"{year}: {part.height:,} rows ({counts.bronze_rows:,} decoded rows)"
        )
        parts.append(part)
    check_year_series(unknown_county, unknown_hispanic, unknown_race)
    manifest.add_note("unknown_county_pregnancies", unknown_county)
    manifest.add_note("unknown_county_hispanic_pregnancies", unknown_hispanic)
    manifest.add_note("georgia_pregnancies_of_unknown_race", unknown_race)
    manifest.add_note("summary_row_checks", checks)
    codes = tally.record(manifest)
    return pl.concat(parts, how="vertical"), codes


# =============================================================================
# 6. Facts quoted in the prose
# =============================================================================


def mask_race(
    gold: pl.DataFrame, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict]:
    """Decision 8: the unknown share is race_unknown / all pregnancies of the
    place-year (``mother_age = 'all'``); above 20% every race group's
    pregnancies and rate are NULL (rows kept; all, mother's age and
    race_unknown rows untouched). Recorded on the manifest; returns gold and
    the facts the prose quotes."""
    shares = rt.unknown_race_shares(
        gold, count=COUNT, total=pl.col(MOTHER_AGE) == "all"
    )
    gold, over, cells = rt.mask_unknown_race(gold, shares, columns=RACE_MASK_COLUMNS)
    for col, per_year in cells.items():
        if per_year:
            manifest.record_masked(
                col, sum(per_year.values()), RACE_MASK_REASON, years=sorted(per_year)
            )
    by_year = dict(over.group_by("year").len().sort("year").iter_rows())
    manifest.notes[rt.UNKNOWN_RACE_NOTE] = {str(y): n for y, n in by_year.items()}
    facts = {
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
    }
    manifest.add_note("race_mask", facts)
    return gold, facts


def race_break_facts(gold: pl.DataFrame) -> dict:
    """Georgia's race_unknown share by year and the multiracial range once
    settled; the county-years with more than ``UNKNOWN_SHARE_FLAG`` of
    pregnancies race_unknown (stops unless none is from
    ``RACE_COUNTY_SETTLED_FROM`` on and the counties with the most are
    ``BORDER_COUNTIES``)."""
    totals = gold.filter(pl.col(MOTHER_AGE) == "all")
    state = totals.filter(pl.col("county_fips").is_null())
    wide = state.pivot(on="demographic", index="year", values=COUNT).sort("year")
    share = wide.with_columns(share=pl.col(rt.RACE_UNKNOWN) / pl.col("all"))
    peak = share.sort("share").row(-1, named=True)
    settled = wide.filter(pl.col("year") >= RACE_SETTLED_FROM)["multiracial"]
    counties = totals.filter(pl.col("county_fips").is_not_null()).pivot(
        on="demographic", index=["year", "county_fips"], values=COUNT
    )
    counties = counties.with_columns(share=pl.col(rt.RACE_UNKNOWN) / pl.col("all"))
    flagged = counties.filter(pl.col("share") > UNKNOWN_SHARE_FLAG)
    late = flagged.filter(pl.col("year") >= RACE_COUNTY_SETTLED_FROM)
    most = (
        flagged.group_by("county_fips")
        .len()
        .sort(["len", "county_fips"], descending=[True, False])
        .head(len(BORDER_COUNTIES))
    )
    if late.height or set(most["county_fips"]) != set(BORDER_COUNTIES):
        raise ValueError(
            f"county race_unknown shares moved: {late.height} county-years above "
            f"{UNKNOWN_SHARE_FLAG:.0%} from {RACE_COUNTY_SETTLED_FROM}; most "
            f"years: {most.to_dicts()}; update the prose."
        )
    newest = share.row(-1, named=True)
    return {
        "multiracial_settled_min": int(settled.min()),
        "multiracial_settled_max": int(settled.max()),
        "race_unknown_share_max": float(peak["share"]),
        "race_unknown_share_max_year": int(peak["year"]),
        "race_unknown_share_newest": float(newest["share"]),
        "newest_year": int(newest["year"]),
        "county_unknown_flagged": flagged.height,
        "county_unknown_counties": flagged["county_fips"].n_unique(),
        "county_unknown_first_year": int(flagged["year"].min()),
        "county_unknown_last_year": int(flagged["year"].max()),
        "county_unknown_share_max": float(flagged["share"].max()),
        "county_unknown_share_max_settled": float(
            counties.filter(pl.col("year") >= RACE_COUNTY_SETTLED_FROM)["share"].max()
        ),
    }


def facts(gold: pl.DataFrame, manifest: TransformManifest, race_mask: dict) -> dict:
    """Data-derived figures the prose quotes, on the masked gold (the pins
    hold OASIS's figures and are checked before the race mask), checked and
    put on the manifest."""
    masked = bh.no_residents_masked(manifest, RATES)
    published = gold.filter(
        (pl.col(COUNT) > 0) & (pl.col("demographic") != rt.RACE_UNKNOWN)
    )
    ranked = gold.sort(KEY_METRIC, descending=True, nulls_last=True)
    top = ranked.row(0, named=True)
    # The description quotes the highest rate as a small group whose count
    # equals OASIS's female population (1,000 per 1,000), and the highest
    # multiracial rate as the 2008 race break: stop if either stops being so.
    top_multi = ranked.filter(pl.col("demographic") == "multiracial").row(0, named=True)
    if top[KEY_METRIC] != PER or top[COUNT] >= 10 or top_multi["year"] != 2008:
        raise ValueError(f"highest rates moved: {top}; multiracial {top_multi}")
    at_max = ranked.filter(pl.col(KEY_METRIC) == PER).height
    state = gold.filter(pl.col("county_fips").is_null())
    totals = gold.filter(
        (pl.col("demographic") == "all") & (pl.col(MOTHER_AGE) == "all")
    )
    peak = (
        totals.filter(pl.col("county_fips").is_null())
        .sort(COUNT, descending=True)
        .row(0, named=True)
    )
    county_sum = (
        totals.filter(pl.col("county_fips").is_not_null())
        .group_by("year")
        .agg(pl.col(COUNT).sum())
    )
    county_share = {
        y: 1
        - UNKNOWN_COUNTY_PREGNANCIES[y]
        / state.filter(
            (pl.col("year") == y)
            & (pl.col("demographic") == "all")
            & (pl.col(MOTHER_AGE) == "all")
        )[COUNT].item()
        for y in UNKNOWN_COUNTY_PREGNANCIES
    }
    out = {
        "nonzero_rows": published.height,
        "nonzero_rows_without_rate": published[KEY_METRIC].null_count(),
        "no_residents_masked": masked,
        "no_ages_masked": sum(
            int(e["count"])
            for e in manifest.masked_values
            if e["reason"] == bh.NO_AGES_REASON and e["column"] == KEY_METRIC
        ),
        "highest_rate": {
            k: top[k] for k in ("year", "county_fips", "demographic", KEY_METRIC, COUNT)
        },
        "rows_at_1000": at_max,
        "highest_multiracial_rate": {
            k: top_multi[k] for k in ("year", "county_fips", KEY_METRIC, COUNT)
        },
        "peak_year": int(peak["year"]),
        "peak_pregnancies": int(peak[COUNT]),
        "county_sum_by_year": dict(county_sum.sort("year").iter_rows()),
        "counties_share_of_georgia": county_share,
        "race_mask": race_mask,
        "race_masked_rows": gold.filter(pl.col(COUNT).is_null()).height,
        **race_break_facts(gold),
    }
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 7. Contract prose
# =============================================================================

TITLE = "Pregnancies"
SUMMARY = (
    "Pregnancies (live births, fetal deaths and induced terminations) and the "
    "pregnancy rate by the mother's race and ethnicity and age, Georgia and its "
    f"counties, {YEARS_TEXT} (DPH OASIS)."
)

_UNKNOWN_SPAN = (
    f"{min(UNKNOWN_COUNTY_PREGNANCIES.values()):,}-"
    f"{max(UNKNOWN_COUNTY_PREGNANCIES.values()):,}"
)

DEFINITION_SENTENCE = (
    "A pregnancy, in OASIS's definition, is a conception that ends in a live "
    "birth, a fetal death (any gestational age) or an induced termination, "
    "counted once however many babies are born; ectopic and molar pregnancies "
    "are not counted."
)
SUBTRACTION_SENTENCE = (
    "Pregnancies minus live births (and fetal deaths) is not a count of induced "
    "terminations: a twin delivery is one pregnancy but two births, and the "
    "fetal deaths topic counts only 20 or more weeks' gestation, so the "
    "platform publishes no termination figure."
)
TERMINATIONS_SENTENCE = (
    "Induced terminations are those reported to Georgia DPH, likely only those "
    "performed in Georgia: OASIS does not say whether terminations of Georgia "
    "residents in other states are counted."
)
MOTHER_AGE_SENTENCE = (
    "mother_age is the woman's age in OASIS's mother's age groups (10_14, "
    "15_17, 18_19, then five-year groups to 40_44, and 45_55); the groups add "
    "up to all. OASIS splits the teen years into 15_17 and 18_19 and publishes "
    "no 15-19 rate."
)
SUPPRESSION_SENTENCE = (
    "OASIS publishes every pregnancy count, however small, and withholds the "
    "rate on 1-4 pregnancies (NULL here); the platform adds no suppression of "
    "its own and never recomputes a withheld rate."
)
NOT_SERVED_SENTENCE = (
    "Not served here: OASIS's first and repeat pregnancies (another measure "
    "family, kept in bronze); the module offers no sex, payer, SES or "
    "education breakdown."
)


def description_text() -> str:
    return (
        "Pregnancies of Georgia-resident women, by county of residence, Georgia "
        f"and each of its 159 counties, {YEARS_TEXT}, overall, by the mother's "
        "race and ethnicity and by her age (never crossed), from Georgia DPH's "
        "OASIS: OASIS's pregnancy rate per 1,000 females (key metric: females "
        "aged 10-55, or of the row's age group) and the number of pregnancies. "
        f"{DEFINITION_SENTENCE} Use it for pregnancy and teen pregnancy rates "
        "(15_17 and 18_19), trends, and comparisons by race and by age. Live "
        "births are the OASIS births topic (health); this topic does not split "
        "pregnancies by outcome."
    )


def race_break_prose(f: dict) -> str:
    """The race recording break, quoted from the pins and ``race_break_facts``."""
    multi, white, native = (
        RACE_BREAK_PREGNANCIES[g] for g in ("multiracial", "white", "native_american")
    )
    top = f["highest_multiracial_rate"]
    tift_black = RACE_BREAK_COUNTY_PREGNANCIES[(TIFT, "black")]
    tift_unknown = RACE_BREAK_COUNTY_PREGNANCIES[(TIFT, rt.RACE_UNKNOWN)][2011]
    sumter = RACE_BREAK_COUNTY_PREGNANCIES[(SUMTER, "hispanic")]
    border = ", ".join(list(BORDER_COUNTIES.values())[:-1])
    border += f" and {list(BORDER_COUNTIES.values())[-1]}"
    return (
        "The race groups' series break in 2007-2008, which looks like a change in "
        "how the mother's race was recorded (our reading; OASIS documents none), "
        "as in the births topic: multiracial pregnancies rose from "
        f"{multi[2006]:,} in 2006 to {multi[2007]:,} in 2007 and {multi[2008]:,} "
        f"in 2008 ({multi[2009]:,} in 2009), then held between "
        f"{f['multiracial_settled_min']:,} and {f['multiracial_settled_max']:,} a "
        f"year from {RACE_SETTLED_FROM}, so multiracial figures of 2007-2009 are "
        "not comparable with other years (the highest multiracial rate, "
        f"{top[KEY_METRIC]:,.1f} per 1,000, is county {top['county_fips']} in "
        f"{top['year']}); white pregnancies fell from {white[2007]:,} to "
        f"{white[2008]:,} and native_american from {native[2007]:,} to "
        f"{native[2008]:,} in 2008. race_unknown (unknown ethnicity, and from "
        f"{UNKNOWN_RACE_FROM} also pregnancies recorded with no race, every year "
        "since, unlike births) peaks at "
        f"{f['race_unknown_share_max']:.1%} of Georgia's pregnancies in "
        f"{f['race_unknown_share_max_year']} ({f['race_unknown_share_newest']:.1%} "
        f"in {f['newest_year']}), so the race groups run that much low. Counties "
        f"break harder and for longer: in {f['county_unknown_flagged']} "
        f"county-years of {f['county_unknown_first_year']}-"
        f"{f['county_unknown_last_year']} (none since; "
        f"{f['county_unknown_counties']} counties) more than "
        f"{UNKNOWN_SHARE_FLAG:.0%} of pregnancies have no recorded race or "
        f"ethnicity, up to {f['county_unknown_share_max']:.0%}, most often in "
        f"{border} (the Tennessee border) and in Tift and nearby counties from "
        f"2007, so OASIS's race groups for those county-years run far low (Tift: "
        f"{tift_unknown} of its pregnancies in 2011 had no recorded race or "
        "ethnicity, and OASIS counts its black pregnancies as "
        f"{tift_black[2011]} in 2011 and {tift_black[2013]} in 2013). Hispanic "
        "pregnancies spiked in Sumter, Walton and Macon in 2008-2009 (Sumter: "
        f"{sumter[2007]}, {sumter[2008]}, {sumter[2009]} and {sumter[2010]} in "
        "2007-2010). Compare a county's race groups over time from "
        f"{RACE_COUNTY_SETTLED_FROM} only (its race_unknown share has been at "
        f"most {f['county_unknown_share_max_settled']:.0%} since). Those "
        "county-years, and the others with more than 20% of pregnancies of "
        "unknown race, have their race groups NULL here (our mask), Tift's 2011 "
        "black pregnancies among them."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    without = f["nonzero_rows_without_rate"] / f["nonzero_rows"]
    shares = f["counties_share_of_georgia"]
    hisp = UNKNOWN_COUNTY_HISPANIC
    return (
        "Pregnancies, not births: each ends in a live birth, a fetal death or an "
        f"induced termination, and twins count once. {KEY_METRIC} is per 1,000 "
        "females aged 10-55 (or of the row's mother_age group). From "
        f"{UNKNOWN_COUNTY_FROM} OASIS places {_UNKNOWN_SPAN} pregnancies a year in "
        "no county, counted only in Georgia's row, so county counts and rates "
        f"from {UNKNOWN_COUNTY_FROM} run low. Rates are NULL on 1-4 pregnancies. "
        "Compare race groups from "
        f"{RACE_SETTLED_FROM} (Georgia) or {RACE_COUNTY_SETTLED_FROM} (counties); "
        "NULL where over 20% lack race (our mask). "
        f"{DEFINITION_SENTENCE} Placed by the woman's county of residence, not "
        f"where the pregnancy ended. {SUBTRACTION_SENTENCE} "
        f"{TERMINATIONS_SENTENCE} "
        "OASIS's Unknown Georgia County holds "
        + ", ".join(f"{n:,} in {y}" for y, n in UNKNOWN_COUNTY_PREGNANCIES.items())
        + f" (none before {UNKNOWN_COUNTY_FROM}): the counties add up to "
        + ", ".join(f"{s:.1%} of Georgia in {y}" for y, s in shares.items())
        + ", and to all of Georgia in every earlier year. They are not live "
        "births or fetal deaths of 20+ weeks (OASIS's births and fetal deaths "
        "modules place every one in a county), so they are induced terminations "
        "or earlier fetal deaths with no county recorded (our reading). OASIS "
        "records "
        f"{hisp[UNKNOWN_COUNTY_FROM]:,} of them as Hispanic in "
        f"{UNKNOWN_COUNTY_FROM} and none in "
        + " or ".join(str(y) for y, n in hisp.items() if n == 0)
        + " (none of unknown ethnicity either), so Georgia's hispanic row of "
        "those years may run low. "
        f"{race_break_prose(f)} {race_mask_sentence(f)} {bh.RACE_SENTENCE} "
        f"{MOTHER_AGE_SENTENCE} "
        "The 45_55 group and the all-ages rate include women and females aged "
        f"55. {bh.ONE_WAY_SENTENCE} {SUPPRESSION_SENTENCE} {without:.0%} of rows "
        "with at least one pregnancy have no rate, mostly 1-4 pregnancies in "
        "small counties and groups. A race group with no residents in a county "
        "has no rate (NULL; OASIS shows 0, our mask), and neither has one with "
        "residents but nobody aged 10-59 (OASIS's population by age, race and "
        f"ethnicity; {f['no_ages_masked']:,} rows, also our mask). One with "
        "residents of those ages but no females aged 10-55 would keep OASIS's 0: "
        "our bronze holds no female population by race (its population requests "
        "never cross race with sex), so it cannot be told. The rate's "
        "denominators are OASIS's population module (Census Bureau estimates as "
        "OASIS publishes them): pregnancies x 1,000 / the female population of "
        "the age group reproduces every published rate of 10_14 through 40_44, "
        "but no population is published here (the all-ages and 45_55 "
        "denominators include age 55, which the module's five-year bands cannot "
        "give, and bronze holds no female population by race), so rates do not "
        f"pool across rows. {EXPECTED_YEARS[-1]} is the newest year. Pregnancies add "
        "up across the mother's ages, and across the race groups (with "
        "race_unknown) except in the county-years our race mask NULLs them, "
        "where a race group's counties also fall short of Georgia's row. "
        f"{NOT_SERVED_SENTENCE} "
        "tract_geoid is always NULL."
    )


USAGE = (
    f"Compare places, race groups or mother's ages with {KEY_METRIC} (per 1,000 "
    "females of the row's ages); never add or average it across rows, and since "
    "no population is published, rates do not pool: to combine places, add "
    f"{COUNT} only. Pin demographic = 'all' and mother_age = 'all' for totals; "
    "the two are never crossed, so filter one and leave the other at 'all'. "
    "Pregnancies add up across mother's ages, and across the race groups (with "
    "race_unknown) except where our race mask NULLs a county-year's race "
    "groups (2000-2012; a race group's SUM across counties skips them). "
    f"Counties add up to Georgia through {UNKNOWN_COUNTY_FROM - 1}; "
    f"from {UNKNOWN_COUNTY_FROM}, to Georgia minus the pregnancies OASIS places "
    "in no county, so compare a county's figures across "
    f"{UNKNOWN_COUNTY_FROM - 1}-{UNKNOWN_COUNTY_FROM} with care. Never subtract "
    "births from pregnancies to count terminations (see limitations). Read "
    "directly with DuckDB over Parquet."
)


def race_mask_sentence(f: dict) -> str:
    """Decision 8 in ``limitations``."""
    m = f["race_mask"]
    georgia = m["georgia_years"]
    return (
        "Where race or ethnicity is unknown for more than 20% of a place-year's "
        "pregnancies (race_unknown / all), the race groups' pregnancies and "
        "rates for that place and year are NULL (our mask, OASIS's own 20% "
        "threshold for missing items): each group's count would miss its share "
        "of the unknowns, so its rate runs low and its trend follows the "
        "recording. The all, mother's age and race_unknown rows are kept, so "
        f"the unknown share stays visible. That covers {m['place_years']:,} "
        f"place-years ({m['first_year']}-{m['last_year']}, {m['counties']} "
        "counties; "
        + (f"Georgia in {', '.join(map(str, georgia))}" if georgia else "never Georgia")
        + f"; {m['cells'][COUNT]:,} race-group rows)."
    )


def race_mask_meaning(f: dict) -> str:
    """Decision 8 in a column's ``null_meaning``."""
    return (
        " NULL on every race group's row of a place-year whose pregnancies are "
        f"more than 20% race_unknown (our mask; {f['race_mask']['place_years']:,} "
        "place-years)."
    )


def rate_null_meaning(codes: dict[str, int], masked: int, masked_ages: int) -> str:
    """``null_meaning`` of the rate from the codes present and both masks
    (decisions 5a and 5b)."""
    text = rt.rate_null_meaning(
        codes, adjusted=False, residual=None, event="pregnancies", no_population=masked
    )
    return (
        text + " Also NULL where the group has residents but nobody aged 10-59 "
        "(OASIS's population by age, race and ethnicity, both sexes), so no "
        "females of the rate's ages, and no pregnancies, where OASIS shows 0: a "
        f"rate on no population is undefined (our mask, {masked_ages:,} rows). "
        "Never recompute a withheld rate from the counts."
    )


def column_specs(codes: dict[str, dict[str, int]], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    top = f["highest_rate"]
    multi = f["highest_multiracial_rate"]
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2025,
            "description": (
                f"Calendar year the pregnancy ended (birth, fetal death or "
                f"termination), {YEARS_TEXT}."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": FULTON,
            "description": (
                "5-digit FIPS of the woman's county of residence (FK to the "
                "counties dimension); NULL on Georgia's statewide row, which "
                f"from {UNKNOWN_COUNTY_FROM} also counts pregnancies OASIS places "
                "in no county."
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
                "county-year's pregnancies of unknown race, 2000-2012). A race "
                "group's row has mother_age = 'all' (never crossed)."
            ),
        },
        {
            "name": MOTHER_AGE,
            "type": "string",
            "nullable": False,
            "example": "all",
            "short_description": "The woman's age group",
            "description": (
                "The woman's age in OASIS's mother's age groups: all, 10_14, "
                "15_17, 18_19, 20_24, 25_29, 30_34, 35_39, 40_44 and 45_55 (to "
                "55 inclusive). The groups add up to all. A mother's age row has "
                "demographic = 'all' (never crossed). Teen pregnancies are 15_17 "
                "plus 18_19 (OASIS publishes no 15-19 rate)."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "short_description": (
                "Pregnancies per 1,000 females (aged 10-55, or of the row's age group)"
            ),
            "null_meaning": rate_null_meaning(
                codes[KEY_METRIC],
                f["no_residents_masked"][KEY_METRIC],
                f["no_ages_masked"],
            )
            + race_mask_meaning(f),
            "description": (
                "OASIS's pregnancy rate: pregnancies per 1,000 females of the "
                "same ages in the place and group. On a mother_age = 'all' row "
                "the females are aged 10-55; on a mother's age row, the females "
                "of that age group (15_17 and 18_19 give the teen pregnancy "
                "rates). Race rows divide by the group's females 10-55. Never add "
                "or average it across rows. 0 where the group had no pregnancies; "
                "NULL where a race group has no residents in the place, or none "
                "aged 10-59. Georgia "
                "2025: 45.0 (157,295 pregnancies); 15_17: 8.1. The highest, "
                f"{top[KEY_METRIC]:,.1f} ({f['rows_at_1000']} row(s); "
                f"{top['demographic']}, county {top['county_fips']}, {top['year']}: "
                f"{top[COUNT]:,} pregnancies), is preserved as published: a small "
                "group whose count equals OASIS's female population estimate. "
                "The multiracial rates of 2008 (up to "
                f"{multi[KEY_METRIC]:,.1f}, county {multi['county_fips']}) are the "
                "2007-2008 race recording break (see limitations). County rates "
                f"from {UNKNOWN_COUNTY_FROM} leave out the pregnancies OASIS places "
                "in no county."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            # Decision 8 NULLs race groups' counts.
            "nullable": True,
            "null_meaning": race_mask_meaning(f).strip()
            + " The all, mother's age and race_unknown rows always carry it.",
            "description": (
                "Pregnancies of women resident in the place, in the group: live "
                "births, fetal deaths and induced terminations, one per "
                "conception (twins are one pregnancy). OASIS publishes every "
                "count, however small. race_unknown is our subtraction from "
                "OASIS's counts. Georgia 2025: 157,295."
            ),
        },
    ]


# =============================================================================
# 8. Quality checks (§15b)
# =============================================================================


def _partition_check(
    name: str, part_col: str, parts: list[str], other: str, description: str
) -> dict:
    """Pregnancies of ``parts`` (values of ``part_col``, the other breakdown
    at 'all') add up to the total row's, where every part is published (the
    race mask NULLs race groups)."""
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


def _state_vs_counties(where: str) -> str:
    """Per (year, demographic, mother_age): Georgia's and the counties'
    pregnancies and the counties with a count (``k``), filtered by ``where``
    on the grouped rows."""
    return (
        f"SELECT COUNT(*) FROM (SELECT year, demographic, {MOTHER_AGE}, "
        f"SUM(CASE WHEN county_fips IS NULL THEN {COUNT} END) AS state, "
        f"SUM(CASE WHEN county_fips IS NOT NULL THEN {COUNT} END) AS counties, "
        f"COUNT(CASE WHEN county_fips IS NOT NULL THEN {COUNT} END) AS k "
        f"FROM {{object}} GROUP BY year, demographic, {MOTHER_AGE}) WHERE {where}"
    )


def count_null_check() -> dict:
    """Decision 8's converse: num_pregnancies is NULL only on a race group's
    row of a place-year the race mask covers (OASIS publishes every count)."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    return {
        "name": "num_pregnancies_null_only_where_race_masked",
        "description": (
            f"{COUNT} is NULL only on a race group's row of a place-year whose "
            "pregnancies are more than 20% race_unknown (our mask); OASIS "
            "publishes every other count."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} f LEFT JOIN (SELECT year, county_fips, "
            f"MAX(CASE WHEN demographic = 'all' THEN {COUNT} END) AS t_all, "
            f"MAX(CASE WHEN demographic = '{rt.RACE_UNKNOWN}' THEN {COUNT} END) AS "
            f"t_unknown FROM {{object}} WHERE {MOTHER_AGE} = 'all' GROUP BY year, "
            "county_fips) t ON f.year = t.year AND f.county_fips IS NOT DISTINCT "
            f"FROM t.county_fips WHERE f.{COUNT} IS NULL AND NOT (f.demographic IN "
            f"({groups}) AND f.{MOTHER_AGE} = 'all' AND t.t_all > 0 AND "
            "t.t_unknown * 5 > t.t_all)"
        ),
        "mustBe": 0,
    }


def quality_checks() -> list[dict]:
    totals = f"demographic = 'all' AND {MOTHER_AGE} = 'all'"
    gap = " ".join(f"WHEN {y} THEN {n}" for y, n in UNKNOWN_COUNTY_PREGNANCIES.items())
    return [
        {
            "name": "rate_withheld_on_1_to_4_pregnancies",
            "description": "OASIS withholds the rate on 1-4 pregnancies: NULL.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} BETWEEN 1 AND 4 "
                f"AND {KEY_METRIC} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "zero_pregnancies_zero_rate",
            "description": (
                "A group with no pregnancies has a rate of 0 where published "
                "(NULL where it has no residents, or none aged 10-59: our masks)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} = 0 AND "
                f"COALESCE({KEY_METRIC}, 0) <> 0"
            ),
            "mustBe": 0,
        },
        # data-review-claude Fix 2: the converse invariants.
        {
            "name": "positive_count_has_nonzero_rate",
            "description": "A group with pregnancies never has a rate of 0.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} > 0 AND "
                f"{KEY_METRIC} = 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "totals_and_ages_rate_null_only_on_1_to_4",
            "description": (
                "On the totals and the mother's age rows (demographic = 'all') "
                "the rate is NULL only where OASIS withholds it, on 1-4 "
                "pregnancies (every age group has females in every place)."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE demographic = 'all' AND "
                f"{KEY_METRIC} IS NULL AND {COUNT} NOT BETWEEN 1 AND 4"
            ),
            "mustBe": 0,
        },
        {
            "name": "rate_at_most_1000",
            "description": (
                "OASIS codes a rate whose pregnancies exceed its females (-3), "
                "so no published rate is above 1,000 per 1,000."
            ),
            "dimension": "accuracy",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} > 1000",
            "mustBe": 0,
        },
        {
            "name": "totals_carry_rate",
            "description": "Every all-ages total (Georgia and each county) has a rate.",
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {totals} AND {KEY_METRIC} "
                "IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "race_unknown_has_no_rate",
            "description": "race_unknown is a count only: no rate.",
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE demographic = 'race_unknown' "
                f"AND {KEY_METRIC} IS NOT NULL"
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
                f"{MOTHER_AGE} <> 'all'"
            ),
            "mustBe": 0,
        },
        _partition_check(
            "race_groups_add_to_all",
            "demographic",
            [*rt.KNOWN_RACE_GROUPS, rt.RACE_UNKNOWN],
            MOTHER_AGE,
            "The seven race groups plus race_unknown add up to all (where every "
            "group's count is published: the race mask NULLs them).",
        ),
        _partition_check(
            "mother_ages_add_to_all",
            MOTHER_AGE,
            list(bh.AGE_GROUPS),
            "demographic",
            "The mother's age groups add up to all.",
        ),
        rt.unknown_race_check(
            COUNT, list(RACE_MASK_COLUMNS), total_where=f"{MOTHER_AGE} = 'all'"
        ),
        count_null_check(),
        {
            "name": "counties_add_to_georgia_before_unknown_county",
            "description": (
                "Through "
                f"{UNKNOWN_COUNTY_FROM - 1} county pregnancies add up to Georgia's "
                "row for every group and age (where every county's is published: "
                "the race mask NULLs race groups' in some county-years, skipped; "
                "race_group_counties_bounded_by_georgia bounds them)."
            ),
            "dimension": "consistency",
            "query": _state_vs_counties(
                f"year < {UNKNOWN_COUNTY_FROM} AND k = 159 AND (state IS NULL OR "
                "counties IS NULL OR state <> counties)"
            ),
            "mustBe": 0,
        },
        bh.race_counties_bounded_check(
            COUNT,
            name="race_group_counties_bounded_by_georgia",
            description=(
                f"Through {UNKNOWN_COUNTY_FROM - 1}, for each race group and year: "
                "Georgia's pregnancies minus the counties' published ones lie "
                "between 0 and the masked counties' pregnancies of known race "
                "(all minus race_unknown), so 0 where the race mask NULLs no "
                "county: there the race groups' counties add up to Georgia."
            ),
            where=f"{MOTHER_AGE} = 'all' AND year < {UNKNOWN_COUNTY_FROM}",
        ),
        {
            "name": "counties_never_exceed_georgia",
            "description": (
                "County pregnancies never add up to more than Georgia's row "
                "(from "
                f"{UNKNOWN_COUNTY_FROM} Georgia also counts the unknown county)."
            ),
            "dimension": "consistency",
            "query": _state_vs_counties(
                "state IS NULL OR counties IS NULL OR counties > state"
            ),
            "mustBe": 0,
        },
        {
            "name": "georgia_minus_counties_is_unknown_county",
            "description": (
                "On the all-ages totals, Georgia minus the counties is the "
                "pregnancies OASIS places in Unknown Georgia County: "
                + ", ".join(
                    f"{n:,} in {y}" for y, n in UNKNOWN_COUNTY_PREGNANCIES.items()
                )
                + ", 0 in every other year."
            ),
            "dimension": "accuracy",
            "query": _state_vs_counties(
                f"demographic = 'all' AND {MOTHER_AGE} = 'all' AND "
                f"state - counties <> CASE year {gap} ELSE 0 END"
            ),
            "mustBe": 0,
        },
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
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(),
        title=TITLE,
        summary=SUMMARY,
        columns=column_specs(codes, f),
        source=(
            f"{SOURCE} (definitions: {DEFINITIONS_URL}); female population for "
            "the rate's checks: OASIS population module (Census Bureau estimates "
            "as OASIS publishes them)"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations_text(f),
        usage=USAGE,
        quality_checks=quality_checks(),
        # OASIS withholds rates (never counts): NULL means withheld or not
        # computable; a 0 count is a real zero (OASIS's null cell).
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "teen pregnancy",
                "pregnancy rate",
                "pregnant women",
                "conceptions",
                "pregnancies by age",
                "expecting mothers",
                "maternal age",
                "pregnancies by race",
                "pregnancies and births",
            ],
            "es": [
                "embarazo adolescente",
                "tasa de embarazo",
                "mujeres embarazadas",
                "embarazos por edad",
                "concepciones",
                "madres gestantes",
                "edad materna",
                "embarazos por raza",
                "embarazos y nacimientos",
            ],
        },
    )


# =============================================================================
# 9. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    years = bh.check_bronze_years(EXPECTED_YEARS, SOURCE_SPEC)
    for key, value in check_page_lists().items():
        manifest.add_note(key, value)
    gold, codes = build_gold(years, manifest)
    # The §4b masks (a rate on no residents, decisions 5a and 5b) ran per year
    # and are on the manifest. The pins hold OASIS's figures: checked before
    # our race mask (decision 8); the prose's facts are the served gold's.
    bh.assert_pins(gold, PINS, RATES)
    gold, race_mask = mask_race(gold, manifest)
    f = facts(gold, manifest, race_mask)

    spike_result = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    # num_pregnancies is NULL on the race mask's rows (decision 8), bounded by
    # the quality check num_pregnancies_null_only_where_race_masked.
    validate_output(gold, required_non_null=["year", "demographic", MOTHER_AGE])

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

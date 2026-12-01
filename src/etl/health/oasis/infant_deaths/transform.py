"""Transform OASIS infant mortality (by year of death) into infant_deaths.

Infant deaths (under 1 year) of Georgia residents by year of death, for
Georgia and its 159 counties, 2000-2025: the number of deaths, OASIS's rate
per 1,000 live births (key metric) and the live births it divides by, by age
at death (all, neonatal, early neonatal, late neonatal, postneonatal), by
OASIS's infant cause list (nested) and overall, by race and ethnicity
(platform race groups) and by sex.

Bronze (this topic's ``bronze:`` field):

- ``data/bronze/health/oasis/dtt_infantmortality``: the Infant Mortality
  module's GetData responses, ``none`` and ``sex`` (all 19 causes in one
  request) and ``race-eth`` (one cause per request, 19 a year); its ``ses``
  responses are read only for the SES check (decision 8);
- ``data/bronze/health/oasis/dtt_birth``: the Births module's ``none``,
  ``race-eth`` and ``ses`` responses, for ``num_births``;
- ``data/bronze/health/oasis/dtt_mortality``: the Mortality module's
  ``age-race-eth`` and ``age-sex`` responses (all causes), read only to prove
  whose race the deaths carry (decision 6).

Reading goes through the OASIS rate-topic helper's public functions
(``_rate_topic``: ``response_files``, ``decode_file``, ``page_rules``,
``race_eth_rows``, ``sex_rows``, ``check_race_eth_identities``,
``county_fips_map``, ``attach_geography``, ``check_bronze_years``,
``check_page_cause_tree``), never its private ones; the age-at-death split,
the cause tree, the births reader, the rate proof and the no-births mask are
``src/etl/health/oasis/_infant.py``, which the birth-cohort topic can share.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment:
SINGLE TOPIC, "infant death, by year of death"): infant, early neonatal, late
neonatal, neonatal and postneonatal deaths are the same event (an infant
death) at different ages, so they are one ``age_at_death`` categorical, and
each rate is its deaths per 1,000 live births. OASIS's percent measures (by
cause, within state, births within state) are computable and not served.

Key metric (§4c): ``death_rate_per_1k_births`` (``rate_per_population``: a
per-N rate, the per-N in its name), with ``num_deaths`` its
``metric_component`` numerator and ``num_births`` its denominator: births are
a count OASIS publishes (its births module), and deaths x 1,000 / births
reproduces every published rate of every row whose births are known (decision
4). No ``pooled_rates``: the components already say how rows pool (SUM(deaths)
x 1,000 / SUM(births)).

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (pinned:
   ``EXPECTED_YEARS``). ``year`` is the calendar year of death; the births
   are those of the same calendar year (OASIS's period rate: a death in
   January may be of a baby born the year before), so no ``year_meaning``.
2. **The state row is OASIS's ``Georgia`` row.** ``County Summary`` and the
   ``Selected ... Total`` rows are cross-checks only (manifest note
   ``summary_row_checks``). Counties add up to Georgia (deaths and births),
   except a race group's in the place-years decision 12's mask NULLs
   (data-review-claude Fix 2, 2026-10-30).
3. **Age at death** (``_infant`` decision 1): ``all``, ``neonatal``,
   ``early_neonatal``, ``late_neonatal``, ``postneonatal``; all = neonatal +
   postneonatal and neonatal = early + late on every decoded row.
   ``age_at_death`` is ``non_additive`` (neonatal contains its two parts, and
   births repeat on every age).
4. **Causes nest** (``_infant.infant_causes``, ``CauseList.nested``): 4
   groups and the 14 causes listed in them, plus ``all``. The page's list
   must be the tree exactly (``rt.check_page_cause_tree``). OASIS's
   ``Selected Causes Total`` is the sum of the selected listed causes, groups
   and total left out (DefInfantDeath.html; checked on every response that
   selects several causes: ``none``, ``sex``). No group's listed causes add
   up to it, and the 4 groups leave infant deaths in none of them (Georgia
   2024: 712 of 817); no residual is computed (a nested list's residual would
   be a fifth, unnamed group). ``cause`` is ``non_additive``.
5. **Births** (``_infant.read_births``): ``all`` and the seven race groups
   from the births module (by the mother's race and ethnicity). The births
   module has no sex breakdown (the page has no sex control), so male and
   female rows have ``num_births`` NULL; OASIS's sex rates divide by births of
   the infant's sex (their implied denominators, deaths x 1,000 / rate, are
   whole numbers that add up to all births: Georgia 2024 64,593 + 61,711 =
   126,304), but no birth count is derived from a rate or from OASIS's
   "Percent of Births Within State". ``race_unknown`` is our residual of deaths
   only: no births, no rate.
6. **Race is the infant's, births are by the mother's.** OASIS's infant deaths
   equal its mortality module's deaths under age 1 in every race x ethnicity
   cell and every sex cell, every place and year (checked every run, decision
   6's note ``race_matches_mortality_under_1``), so they carry the death
   record's race and ethnicity of the infant; the births OASIS divides by are
   the births module's, by the mother's race and ethnicity (OASIS's known
   data issues page: imputing the mother's race in birth data lowered the
   white infant mortality rate). ``limitations`` says so inside Data Talk's
   cut.
7. **Codes and masks.** Deaths are never coded (the run stops otherwise).
   Rates: OASIS's ``-5`` (1-4 deaths) only; every withheld rate has 1-4
   deaths and every 1-4-death row has a withheld rate (stop otherwise).
   NULL with a ``null_meaning`` worded from the codes present. The §4b mask
   (the only one; decision 12's race mask is a quality mask): no rate where
   births are 0 (``_infant`` decision 5), per year on the manifest; a sex row
   that would need it (OASIS's percent of births within state 0 for that sex)
   stops the run, since its births are unknown.
8. **SES rows stay in bronze** (not in gold this run). OASIS's SES rates here
   are valid, unlike every module checked before: each divides by the SES
   group's own births (the births module's SES rows), every year (manifest
   note ``ses_rates_check``). Adding an SES category to the demographics
   dimension is Shane's decision.
9. **The period module has no payer list** (its page names no payer option
   file and no request carries one; payer is only in the birth-cohort module).
10. **Pinned probe values**: Georgia 2024 (817 deaths, 126,304 births,
    6.47) and 2025 (866, 125,143, 6.92) with their neonatal and postneonatal
    rows, Fulton 2024 (69, 11,137, 6.20) and 2025, Georgia 2024 by sex, and
    the figures the prose quotes (``PINS``, ``RACE_BREAK_PINS``,
    ``COUNTY_RACE_BREAK_PINS``, ``UNDERREPORT_PINS``; rates at 0.01).
11. **Series caveats, pinned, not masked**: the smaller race groups' breaks
    (native_american deaths 2000-2005; births to multiracial and white
    mothers 2007-2008; race_unknown deaths 2000-2006) and OASIS's own note
    that 2010 is under-reported (836 deaths, against 1,060 in 2009 and 904 in
    2011). Counties break harder (data-review-claude Fix 1): in 84
    county-years of 2000-2012 (none since) more than a quarter of births have
    no recorded race or ethnicity of the mother, so county race-group rates
    there run far high (deaths keep the infant's ethnicity; Tift 2008 black
    263.2 on 19 births). Caveated and pinned, and masked by decision 12.
12. **Race rows where race is mostly unknown** (Shane, 2026-10-29, decision
    3 of the health gold decisions; ``rt.mask_unknown_race``), under the
    orchestrator's two-event rule of 2026-10-30: the rate counts two
    recorded events with race on each, so the unknown share is measured on
    each, on the place-year's all-causes, all-ages rows: deaths
    (race_unknown / all; the infant's race) and live births (1 - the seven
    groups' births / all's; the mother's, the county-years the births topic
    masks). Every race group's deaths (every cause and age) are NULL where
    the deaths' share is above 20%; a place-year with no infant deaths has
    no deaths' share, and its exact 0 counts stay. Every race group's births
    are NULL where the births' share is above 20%, never because of the
    deaths' share alone (data-review-claude Judgment Call 1: 85 deaths-only
    place-years had kept their births NULL). The rate is NULL where either
    count is. The all, male, female and race_unknown rows are kept. Applied
    a year at a time in ``build_gold`` (memory), after that year's pins are
    checked and its all-causes, all-ages rows kept for the county race
    break's facts (they need the race groups' births, which the mask NULLs).
    Checks: the deaths' half both ways (``rt.unknown_race_check`` and its
    converse, deaths NULL only there); the births' half on the place-years
    whose births are published (data-review-claude Fix 1) and, since the
    births' share cannot be read back from masked rows, its converse on the
    masked place-years listed in the contract (the YPLL topics' pattern;
    round-2 Fix 2, 2026-10-30): a race group's births are NULL exactly there,
    the births topic's 97 (``_births.RACE_MASK_PLACE_YEARS``, checked every
    run); each count masked on all of a place-year's race-group rows or
    none, the rate NULL with either; the add-up, hierarchy and county checks
    skip masked groups, and the race groups' county deaths and births are
    bounded there (``race_group_counties_bounded_by_georgia``, round-2 Fix
    4). The county race break quotes OASIS's rates of two births-masked
    county-years (Tift 2008, Catoosa 2009), whose race-group deaths are
    served and births and rates NULL (round-2 Fix 3).

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read. Each response goes through the shared decoder (``_dtt.decode``,
via ``rt.decode_file``), which raises unless the value count is exactly rows
x measures, so there is no partial read; rows per response are on the
manifest (``files_processed``) and every decoded row not carried to gold is
recorded as filtered with its reason. Each decoded row becomes five gold rows
(one per age at death).

Memory: one response is decoded at a time and each year is finished
(checked, reshaped, harmonized, collision-guarded, deduplicated, geography
nulled) before the next is read; gold is exported a year at a time.

Dedup tie-break: a documented no-op. Each (year, place, group, cause, age at
death) is built once; ``sort_col`` = ``num_deaths`` would keep the published
count if a key ever repeated, and the collision guard runs first.

Quality checks authored (§15b): the rate is deaths x 1,000 / births; rates
withheld exactly on 1-4 deaths; a published rate on every other row with
births; 0 deaths -> rate 0 where published; no rate where births are 0;
births NULL on the sex and race_unknown rows (and the race mask's) and the
same on every cause and age of a place and group; race_unknown has no rate;
the race mask's two halves (deaths NULL exactly where the deaths' share is
over 20%; published births only where the births' share is at most 20%, and
births NULL exactly on the listed place-years it masked; each count masked
on all of a place-year's race-group rows or none); the age periods add up;
the cause hierarchy (listed causes within their group, groups within all);
race groups and sexes add up to all; the race groups' births never exceed
all's; counties add up to Georgia (deaths and births; a race group's county
sums bounded where the race mask NULLs some); the full grid every year;
tract_geoid NULL; year >= 2000.

Usage:
    uv run python -m src.etl.health.oasis.infant_deaths.transform
"""

from __future__ import annotations

import gc
import json
import logging
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _births as bh
from src.etl.health.oasis import _infant as inf
from src.etl.health.oasis import _rate_topic as rt
from src.utils.demographics import DEMOGRAPHIC_ALIASES
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "infant_deaths"
MODULE = "infantmortality"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_infantmortality"
MORTALITY_DIR = rt.OASIS_ROOT / "dtt_mortality"
GOLD_DIR = Path("data/gold/health/infant_deaths")

# Every year bronze holds from 2000 on; a new year stops the run until the
# dated prose (2025 is the newest year) is updated.
EXPECTED_YEARS = tuple(range(2000, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"

AGE, DEATHS, BIRTHS, RATE = inf.AGE, inf.DEATHS, inf.BIRTHS, inf.RATE
GEO = rt.GEO
# Read only to tell a sex with no births in a place (decision 7); not served.
PBW = "pct_of_births_within_state"
MEASURES = {**inf.age_measures(), "Percent of Births Within State": PBW}
RATE_COLS = [inf.wide(RATE, a) for a in inf.AGE_VALUES]
DEATH_COLS = inf.death_columns()

CAUSES = inf.infant_causes()
GROUPS: dict[str, list[str]] = {g: list(c) for g, c in (CAUSES.groups or {}).items()}


@dataclass(frozen=True)
class InfantTopic:
    """The attributes ``rt.check_bronze_years`` and ``rt.check_page_cause_tree``
    read (as ``_payer.PayerTopic`` carries them)."""

    module: str = MODULE
    bronze_dir: Path = BRONZE_DIR
    causes: rt.CauseList = CAUSES
    first_year: int = rt.FIRST_YEAR


SPEC = InfantTopic()

# =============================================================================
# 2. Gold schema
# =============================================================================

NATURAL_KEYS = ["year", "county_fips", "tract_geoid", "demographic", "cause", AGE]
METRIC_COLUMNS = [RATE, DEATHS, BIRTHS]
STANDARD_COLUMNS = [*NATURAL_KEYS, *METRIC_COLUMNS, "detail_level"]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "demographic": pl.Utf8,
    "cause": pl.Utf8,
    AGE: pl.Utf8,
    RATE: pl.Float64,
    DEATHS: pl.Int64,
    BIRTHS: pl.Int64,
    "detail_level": pl.Utf8,
}
# The births helper's layout: harmonize, collision guard, dedup and export.
# Dedup tie-break: a no-op by construction (each key is built once); were a
# key ever repeated, the row with the larger published count would be kept.
LAYOUT = bh.Layout(
    natural_keys=tuple(NATURAL_KEYS),
    metric_columns=tuple(METRIC_COLUMNS),
    target_types=TARGET_TYPES,
    sort_col=DEATHS,
)
NUM_PLACES = 160  # Georgia + 159 counties
ROWS_PER_YEAR = NUM_PLACES * len(rt.DEMOGRAPHICS) * len(CAUSES.codes) * len(inf.AGES)
# Groups without a published births count (decision 5).
NO_BIRTHS_GROUPS = (*rt.SEX_GROUPS, rt.RACE_UNKNOWN)

# =============================================================================
# 3. Pins (checked every run; the prose quotes them)
# =============================================================================


def _pin(
    year: int,
    demographic: str = "all",
    cause: str = "all",
    age: str = "all",
    county: str | None = None,
    **values,
) -> dict:
    keys = {"county_fips": county, "year": year, "demographic": demographic}
    return keys | {"cause": cause, AGE: age} | values


# Georgia: deaths, births and rate (rates compare at 0.01).
GA_2024 = {DEATHS: 817, BIRTHS: 126_304, RATE: 6.47}
GA_2025 = {DEATHS: 866, BIRTHS: 125_143, RATE: 6.92}
FULTON = "13121"
FULTON_2024 = {DEATHS: 69, BIRTHS: 11_137, RATE: 6.20}
PINS: list[dict] = [
    _pin(2024, **GA_2024),
    _pin(2024, age="neonatal", **{DEATHS: 517, RATE: 4.09}),
    _pin(2024, age="early_neonatal", **{DEATHS: 396}),
    _pin(2024, age="late_neonatal", **{DEATHS: 121}),
    _pin(2024, age="postneonatal", **{DEATHS: 300, RATE: 2.38}),
    _pin(2024, "male", **{DEATHS: 453, RATE: 7.01}),
    _pin(2024, "female", **{DEATHS: 364, RATE: 5.90}),
    _pin(2024, cause="sids", **{DEATHS: 90}),
    _pin(2024, cause="suffocation", **{DEATHS: 34}),
    _pin(2024, county=FULTON, **FULTON_2024),
    _pin(2025, **GA_2025),
    _pin(2025, age="neonatal", **{DEATHS: 555, RATE: 4.43}),
    _pin(2025, age="postneonatal", **{DEATHS: 311, RATE: 2.49}),
    _pin(2025, county=FULTON, **{DEATHS: 79, BIRTHS: 10_932, RATE: 7.23}),
]


def assert_pins(gold: pl.DataFrame, pins: list[dict]) -> None:
    """Stop unless each pinned row has its documented values (rates at 0.01,
    counts exactly)."""
    for pin in pins:
        cond = pl.lit(True)
        for k in ("year", "demographic", "cause", AGE):
            cond = cond & (pl.col(k) == pin[k])
        fips = pin["county_fips"]
        cond = cond & (
            pl.col("county_fips").is_null()
            if fips is None
            else pl.col("county_fips") == fips
        )
        rows = gold.filter(cond)
        if rows.height != 1:
            raise ValueError(f"pin {pin}: {rows.height} rows")
        row = rows.row(0, named=True)
        for col in METRIC_COLUMNS:
            if col not in pin:
                continue
            got = row[col]
            if col == RATE and got is not None:
                got = round(got, 2)
            if got != pin[col]:
                raise ValueError(f"pin {pin}: {col} is {got}, documented {pin[col]}")


# =============================================================================
# 4. Reading and cross-checks
# =============================================================================


@dataclass
class YearCounts:
    """Row accounting for one year, recorded on the manifest."""

    bronze_rows: int = 0
    summary_rows: int = 0
    unused_race_eth_rows: int = 0
    duplicate_total_rows: int = 0
    race_unknown_rows: int = 0
    births_rows_read: int = 0
    rates_reproduced: int = 0
    no_births_masked: int = 0
    no_births_with_deaths: int = 0
    files: list[tuple[str, str, int]] = field(default_factory=list)


def _add(checks: dict[str, int], name: str, n: int) -> None:
    checks[name] = checks.get(name, 0) + n


def check_page() -> dict[str, list[str]]:
    """The page's cause list is the infant tree exactly, and the page offers
    no payer list (decision 9). Returns the hierarchy as OASIS labels."""
    served = rt.check_page_cause_tree(SPEC)
    catalog = rt.page_script(BRONZE_DIR, MODULE).catalog
    if "payors" in catalog or (BRONZE_DIR / "config" / "data" / "payor.json").exists():
        raise ValueError(
            f"{MODULE}: the page now offers a payer list; revisit decision 9"
        )
    return served


def check_request(request: dict, where: str) -> None:
    """The request's cause list is the infant list and selects no payer."""
    if request.get("CauseSource") != CAUSES.source:
        raise ValueError(f"{where}: CauseSource {request.get('CauseSource')}")
    if request.get("Payor"):
        raise ValueError(f"{where}: a payer selection {request['Payor']} (decision 9)")


def check_counts(frame: pl.DataFrame, where: str) -> None:
    """Decision 7: every death count published, whole and >= 0."""
    for col in DEATH_COLS:
        coded = frame.filter(pl.col(col + rt.CODE).is_not_null()).height
        nulls = frame[col].null_count()
        bad = frame.filter(
            (pl.col(col) != pl.col(col).round(0)) | (pl.col(col) < 0)
        ).height
        if coded or nulls or bad:
            raise ValueError(
                f"{where}: {col}: {coded} coded, {nulls} NULL, {bad} fractional or "
                "negative: the prose says OASIS publishes every death count."
            )


def check_summary_rows(frame: pl.DataFrame, where: str, checks: dict[str, int]) -> None:
    """Decision 2 and ``_infant`` decision 2, on one response."""
    dims = [c for c in ("Race", "Ethnicity", "Sex", "Cause") if c in frame.columns]
    values = DEATH_COLS + RATE_COLS
    if (frame[GEO] == rt.COUNTY_SUMMARY).any():
        _add(
            checks,
            "county_summary_equals_georgia",
            bh.require_equal(
                frame.filter(pl.col(GEO) == rt.COUNTY_SUMMARY).select(dims + values),
                frame.filter(pl.col(GEO) == rt.STATE).select(dims + values),
                dims,
                values,
                "County Summary vs Georgia",
                where,
            ),
        )
    for dim, (total, selected) in rt.LIST_TOTALS.items():
        if dim not in frame.columns or not (frame[dim] == selected).any():
            continue
        rest = [GEO, *(d for d in dims if d != dim)]
        _add(
            checks,
            f"selected_total_equals_all_{dim.lower()}",
            bh.require_equal(
                frame.filter(pl.col(dim) == selected).select(rest + DEATH_COLS),
                frame.filter(pl.col(dim) == total).select(rest + DEATH_COLS),
                rest,
                DEATH_COLS,
                f"{selected} vs {total}",
                where,
            ),
        )
    causes = frame.filter(pl.col("Cause") != rt.SELECTED_CAUSES)["Cause"].n_unique()
    if not (frame["Cause"] == rt.SELECTED_CAUSES).any():
        if causes > 1:
            raise ValueError(f"{where}: several causes and no {rt.SELECTED_CAUSES} row")
        return
    # Nested list: the total is the sum of the selected listed causes only.
    rest = [GEO, *(d for d in dims if d != "Cause")]
    total = frame.filter(pl.col("Cause") == rt.SELECTED_CAUSES).select(
        rest + DEATH_COLS
    )
    listed = (
        frame.filter(pl.col("Cause").is_in(CAUSES.listed_labels))
        .group_by(rest)
        .agg([pl.col(c).sum().alias(f"{c}_l") for c in DEATH_COLS])
    )
    joined = total.join(listed, on=rest, how="left").with_columns(
        [pl.col(f"{c}_l").fill_null(0) for c in DEATH_COLS]
    )
    bad = joined.filter(
        pl.any_horizontal([pl.col(c) != pl.col(f"{c}_l") for c in DEATH_COLS])
    )
    if bad.height:
        raise ValueError(
            f"{where}: {rt.SELECTED_CAUSES} is not the sum of the selected listed "
            f"causes on {bad.height} rows: {bad.head(5)}"
        )
    _add(checks, "selected_causes_total_equals_sum_of_listed_causes", joined.height)


def read_breakdown(
    year: int, breakdown: str, rules, checks: dict[str, int], counts: YearCounts
) -> pl.DataFrame:
    """Every response of one breakdown, checked, summary rows dropped."""
    frames = []
    for path in rt.response_files(BRONZE_DIR, MODULE, year, breakdown, CAUSES.slug):
        frame, request = rt.decode_file(
            path, rules, MEASURES, year=year, fill_dims=["Cause"]
        )
        check_request(request, path.name)
        counts.bronze_rows += frame.height
        counts.files.append((f"{year}/{path.name}", breakdown, frame.height))
        check_counts(frame, path.name)
        _add(checks, "age_periods_add_up", inf.check_age_identities(frame, path.name))
        check_summary_rows(frame, path.name, checks)
        body = frame.filter(~pl.col("is_summary"))
        if breakdown == "race-eth":
            for col in DEATH_COLS:
                _add(
                    checks,
                    "race_eth_identities",
                    rt.check_race_eth_identities(body, [GEO, "Cause"], col, path.name),
                )
        counts.summary_rows += frame.height - body.height
        frames.append(body.drop("is_summary"))
    return pl.concat(frames, how="vertical")


def check_sex_births(sex: pl.DataFrame, where: str) -> int:
    """Decision 7: no male or female row of a place without births of that
    sex (OASIS's percent of births within state 0), whose OASIS rate of 0 we
    could not mask (births by sex are not published). Returns rows checked."""
    rows = sex.filter(pl.col("Sex").is_in(rt.SEX_LABELS))
    zero = rows.filter(pl.col(PBW) == 0)
    if zero.height:
        raise ValueError(
            f"{where}: {zero.height} sex rows with no births of that sex; the "
            f"no-births mask needs births by sex: {zero.head(5)}"
        )
    return rows.height


def map_causes(
    frame: pl.DataFrame, manifest: TransformManifest, year: int
) -> pl.DataFrame:
    """OASIS cause labels -> gold codes; every label known, every cause there."""
    seen = set(frame["Cause"].unique())
    unknown, missing = (
        sorted(seen - set(CAUSES.codes)),
        sorted(set(CAUSES.codes) - seen),
    )
    if unknown or missing:
        raise ValueError(f"{year}: causes not in the map {unknown}, missing {missing}")
    mapped = frame.with_columns(
        pl.col("Cause").replace_strict(CAUSES.codes).alias("cause")
    )
    manifest.record_categorical("cause", CAUSES.codes, mapped["Cause"], mapped["cause"])
    return mapped.drop("Cause")


def record_demographic_slice(manifest: TransformManifest) -> None:
    """The effective DEMOGRAPHIC_ALIASES slice (transform-topic 4.3a): the race
    x ethnicity pairs become labels (rt.RACE_ETH_LABELS); ``Race Unknown``
    labels the computed residual."""
    labels = sorted(set(rt.RACE_ETH_LABELS.values()) | {rt.RACE_UNKNOWN_LABEL})
    labels += [rt.LIST_TOTALS["Sex"][0], *rt.SEX_LABELS]
    slice_ = {lab: DEMOGRAPHIC_ALIASES[lab.upper()] for lab in labels}
    bronze = pl.Series(labels)
    manifest.record_categorical(
        "demographic", slice_, bronze, bronze.replace_strict(slice_)
    )


def add_race_unknown(frame: pl.DataFrame) -> pl.DataFrame:
    """Append ``race_unknown`` = the ``all`` deaths minus the seven race groups'
    (unknown ethnicity, or non-Hispanic of unknown race; ``rt``'s identities
    make it exact). Deaths only: no rate, no births. NULL if any part is
    missing (never: deaths are never coded)."""
    group = [GEO, "cause", AGE]
    parts = frame.filter(pl.col("demographic").is_in(["all", *rt.KNOWN_RACE_GROUPS]))
    resid = parts.group_by(group).agg(
        pl.when(
            pl.col(DEATHS).is_null().any() | (pl.len() != 1 + len(rt.KNOWN_RACE_GROUPS))
        )
        .then(None)
        .otherwise(
            pl.col(DEATHS).filter(pl.col("demographic") == "all").sum()
            - pl.col(DEATHS).filter(pl.col("demographic") != "all").sum()
        )
        .alias(DEATHS)
    )
    bad = resid.filter(pl.col(DEATHS).is_null() | (pl.col(DEATHS) < 0))
    if bad.height:
        raise ValueError(f"race_unknown missing or negative: {bad.head()}")
    resid = resid.with_columns(
        pl.lit(rt.RACE_UNKNOWN).alias("demographic"),
        pl.lit(None, dtype=pl.Int64).alias(DEATHS + rt.CODE),
        pl.lit(None, dtype=pl.Float64).alias(RATE),
        pl.lit(None, dtype=pl.Int64).alias(RATE + rt.CODE),
    )
    return pl.concat([frame, resid.select(frame.columns)], how="vertical_relaxed")


def build_year(
    year: int, rules, manifest: TransformManifest, checks: dict[str, int]
) -> tuple[pl.DataFrame, YearCounts]:
    """One year's rows at the platform grain (``Geography`` still a name):
    ``Geography``, ``demographic``, ``cause``, ``age_at_death``, deaths, rate
    (and their codes) and births."""
    counts = YearCounts()
    wide_cols = [c for col in DEATH_COLS + RATE_COLS for c in (col, col + rt.CODE)]
    keep = [GEO, "Cause", "demographic", *wide_cols]

    none = read_breakdown(year, "none", rules, checks, counts).with_columns(
        pl.lit("all").alias("demographic")
    )
    race_eth = read_breakdown(year, "race-eth", rules, checks, counts)
    sex = read_breakdown(year, "sex", rules, checks, counts)
    _add(checks, "sex_rows_with_births", check_sex_births(sex, f"{MODULE} {year}"))
    check_race_against_mortality(year, {"race-eth": race_eth, "sex": sex}, checks)
    races = rt.race_eth_rows(race_eth).select(keep)
    counts.unused_race_eth_rows = race_eth.height - races.height
    sexes = rt.sex_rows(sex).select(keep)
    record_demographic_slice(manifest)
    # The race x ethnicity All x All rows and the sex All Sexes rows repeat
    # the `none` request: cross-check every count and rate, keep `none`'s.
    for name, rows in (
        ("race_eth_all_equals_none", races),
        ("sex_all_equals_none", sexes),
    ):
        dup = rows.filter(pl.col("demographic") == "all")
        _add(
            checks,
            name,
            bh.require_equal(
                dup.select([GEO, "Cause", *DEATH_COLS, *RATE_COLS]),
                none.select([GEO, "Cause", *DEATH_COLS, *RATE_COLS]),
                [GEO, "Cause"],
                DEATH_COLS + RATE_COLS,
                name,
                str(year),
            ),
        )
        counts.duplicate_total_rows += dup.height
    frame = pl.concat(
        [
            none.select(keep),
            races.filter(pl.col("demographic") != "all"),
            sexes.filter(pl.col("demographic") != "all"),
        ],
        how="vertical",
    )
    frame = map_causes(frame, manifest, year)
    frame = inf.to_long(frame, [GEO, "demographic", "cause"])
    stems = pl.Series(list(inf.AGE_STEMS))
    manifest.record_categorical(
        AGE, inf.AGE_STEMS, stems, stems.replace_strict(inf.AGE_STEMS)
    )
    before = frame.height
    frame = add_race_unknown(frame)
    counts.race_unknown_rows = frame.height - before

    births, counts.births_rows_read = inf.read_births(year, checks)
    frame = frame.join(births, on=[GEO, "demographic"], how="left")
    missing = frame.filter(
        pl.col(BIRTHS).is_null() & ~pl.col("demographic").is_in(NO_BIRTHS_GROUPS)
    )
    if missing.height:
        raise ValueError(f"{year}: no births for {missing.head(5)}")
    counts.rates_reproduced = inf.check_rates(frame, f"{MODULE} {year}")
    check_sex_rates(frame, f"{MODULE} {year}", checks)
    frame, counts.no_births_masked, counts.no_births_with_deaths = inf.mask_no_births(
        frame, f"{MODULE} {year}"
    )
    return frame, counts


def check_sex_rates(frame: pl.DataFrame, where: str, checks: dict[str, int]) -> None:
    """Decision 5: OASIS's male and female rates divide by births of that sex,
    which it does not publish. On every row with deaths and a rate, deaths x
    1,000 / rate (the implied births) must be one whole number per place and
    sex, and where both sexes imply one, they must add up to all births.
    Nothing derived is stored."""
    implied = (
        frame.filter(
            pl.col("demographic").is_in(rt.SEX_GROUPS)
            & pl.col(RATE).is_not_null()
            & (pl.col(DEATHS) > 0)
        )
        .with_columns((pl.col(DEATHS) * inf.PER / pl.col(RATE)).alias("_implied"))
        .group_by(GEO, "demographic")
        .agg(lo=pl.col("_implied").min(), hi=pl.col("_implied").max(), n=pl.len())
    )
    uneven = implied.filter(
        ((pl.col("hi") - pl.col("lo")) > 1e-6 * pl.col("hi"))
        | ((pl.col("lo") - pl.col("lo").round(0)).abs() > 1e-6)
    )
    if uneven.height:
        raise ValueError(
            f"{where}: sex rates imply no single births count: {uneven.head(5)}"
        )
    total = frame.filter(pl.col("demographic") == "all").select(GEO, BIRTHS).unique()
    both = (
        implied.pivot(on="demographic", index=GEO, values="lo")
        .drop_nulls()
        .join(total, on=GEO, how="left")
    )
    off = both.filter((pl.col("male") + pl.col("female") - pl.col(BIRTHS)).abs() > 1e-6)
    if off.height:
        raise ValueError(
            f"{where}: implied births by sex do not add to all: {off.head(5)}"
        )
    _add(checks, "sex_rates_imply_one_whole_births_count", int(implied["n"].sum()))
    _add(checks, "sex_implied_births_add_to_all_births", both.height)


def check_race_against_mortality(
    year: int, frames: dict[str, pl.DataFrame], checks: dict[str, int]
) -> None:
    """Decision 6: the infant module's all-cause deaths (``frames``: the
    year's decoded ``race-eth`` and ``sex`` rows, summary rows dropped) equal
    the mortality module's deaths under age 1, in every race x ethnicity cell
    and every sex cell of every place, OASIS's own race groups and unknown
    cells included."""
    mrules = rt.page_rules(MORTALITY_DIR, "mortality")
    infant_all = inf.wide(DEATHS, "all")
    for breakdown, dims in (("race-eth", ["Race", "Ethnicity"]), ("sex", ["Sex"])):
        infant = frames[breakdown].filter(pl.col("Cause") == CAUSES.total_label)
        pattern = f"mortality_{year}_detailed_c01*_age-{breakdown}.json.gz"
        files = sorted((MORTALITY_DIR / str(year)).glob(pattern))
        if not files:
            raise FileNotFoundError(f"no {pattern} in {MORTALITY_DIR / str(year)}")
        mortality = pl.concat(
            [
                rt.decode_file(p, mrules, {"Deaths": "under_1"}, year=year)[0]
                for p in files
            ]
        ).filter(~pl.col("is_summary") & (pl.col("Age") == "<1 year"))
        _add(
            checks,
            f"infant_deaths_equal_mortality_under_1_{breakdown}",
            bh.require_equal(
                infant.select(GEO, *dims, pl.col(infant_all).alias("deaths")),
                mortality.select(GEO, *dims, pl.col("under_1").alias("deaths")),
                [GEO, *dims],
                ["deaths"],
                f"infant deaths vs mortality under 1 ({breakdown})",
                str(year),
            ),
        )


def check_ses(year: int, rules, out: dict) -> None:
    """Decision 8: whether OASIS's SES rates divide by the SES group's own
    births (the births module's SES rows) or by all births. Every published
    rate with deaths is compared with both (rows not carried to gold)."""
    ses_col = "SES Vulnerability"
    frames = [
        rt.decode_file(p, rules, MEASURES, year=year, fill_dims=["Cause"])[0]
        for p in rt.response_files(BRONZE_DIR, MODULE, year, "ses", CAUSES.slug)
    ]
    ses = pl.concat(frames).filter(~pl.col("is_summary"))
    ses = inf.to_long(ses, [GEO, "Cause", ses_col])
    (path,) = rt.response_files(inf.BIRTH_DIR, inf.BIRTH_MODULE, year, "ses", None)
    births = rt.decode_file(
        path,
        rt.page_rules(inf.BIRTH_DIR, inf.BIRTH_MODULE),
        {"Births": "group"},
        year=year,
    )[0].filter(~pl.col("is_summary"))
    total = births.filter(pl.col(ses_col) == "All Social Vulnerability Indexes").select(
        GEO, pl.col("group").alias("total")
    )
    joined = (
        ses.filter(pl.col(ses_col) != "All Social Vulnerability Indexes")
        .join(births.select(GEO, ses_col, "group"), on=[GEO, ses_col], how="left")
        .join(total, on=GEO, how="left")
        .filter(pl.col(RATE).is_not_null() & (pl.col(DEATHS) > 0))
    )

    def _matches(denominator: str) -> int:
        calc = pl.col(DEATHS) * inf.PER / pl.col(denominator)
        return joined.filter(
            (calc - pl.col(RATE)).abs() <= 1e-9 * pl.max_horizontal(1.0, pl.col(RATE))
        ).height

    out[str(year)] = {
        "files": len(frames),
        "rates_with_deaths": joined.height,
        "equal_deaths_over_group_births": _matches("group"),
        "equal_deaths_over_all_births": _matches("total"),
    }


# =============================================================================
# 5. Finishing a year, the whole run
# =============================================================================


def record_year(
    manifest: TransformManifest, year: int, counts: YearCounts, skipped: int
) -> None:
    """Row accounting: decoded rows in, every row not carried to gold named."""
    manifest.record_bronze(year, counts.bronze_rows)
    for name, breakdown, rows in counts.files:
        manifest.record_file(Path(name), year, breakdown, rows, list(MEASURES))
    manifest.record_filtered(
        year, counts.summary_rows, "oasis_summary_rows_cross_check_only"
    )
    manifest.record_filtered(
        year,
        counts.unused_race_eth_rows,
        "oasis_race_eth_cells_not_a_platform_group (race-only groups including "
        "Hispanic people, ethnicity-only and unknown cells; the unknown cells "
        "are counted in race_unknown)",
    )
    manifest.record_filtered(
        year,
        counts.duplicate_total_rows,
        "race_eth_and_sex_all_rows_duplicate_the_none_request (cross-checked)",
    )
    manifest.record_filtered(year, skipped, "not_georgia_or_a_county")
    manifest.record_masked(
        RATE, counts.no_births_masked, inf.NO_BIRTHS_REASON, years=[year]
    )
    notes = manifest.notes
    notes.setdefault("derived_rows", {})[str(year)] = {
        "age_at_death_rows_per_decoded_row": len(inf.AGES),
        rt.RACE_UNKNOWN: counts.race_unknown_rows,
        "births_rows_read": counts.births_rows_read,
    }
    notes.setdefault("rates_reproduced_from_births", {})[str(year)] = (
        counts.rates_reproduced
    )
    if counts.no_births_with_deaths:
        notes.setdefault(inf.NO_BIRTHS_EVENTS_NOTE, {})[str(year)] = (
            counts.no_births_with_deaths
        )


def finish_year(frame: pl.DataFrame, codes: dict[str, dict[str, int]]) -> pl.DataFrame:
    """One year's rows (with geography and ``year``) as gold: rate codes
    tallied (``codes``: year -> code -> rows), codes dropped, then
    ``_births.finish_year`` (the gold layout, the collision guard, the dedup
    and geography nulling). Every key includes ``year``, so per-year guard and
    dedup are the full checks."""
    for year, per in rt.code_counts_by_year(frame, [RATE])[RATE].items():
        codes[year] = per
    frame = frame.drop(DEATHS + rt.CODE, RATE + rt.CODE).with_columns(
        pl.col(DEATHS).cast(pl.Int64)
    )
    return bh.finish_year(frame, LAYOUT)


RACE_MASK_COLUMNS = (DEATHS, RATE, BIRTHS)
# The two-event rule (orchestrator, 2026-10-30): each count by its own
# event's share; the rate with either.
DEATHS_MASK_COLUMNS = (DEATHS, RATE)
BIRTHS_MASK_COLUMNS = (BIRTHS, RATE)
DEATHS_MASK_REASON = (
    "race or ethnicity unknown for more than 20% of the place-year's infant "
    "deaths (the infant's; race_unknown / all, all causes and ages): each known "
    "race group's deaths and rate are NULL on every cause and age, births and "
    "row kept (our mask)"
)
BIRTHS_MASK_REASON = (
    "the mother's race or ethnicity unknown for more than 20% of the "
    "place-year's live births (1 - the seven groups' births / all's; the "
    "county-years the births topic masks): each known race group's births and "
    "rate are NULL on every cause and age, deaths and row kept (our mask)"
)


def race_unknown_shares(part: pl.DataFrame) -> pl.DataFrame:
    """Each place-year's unknown shares of the rate's two events, on the
    all-causes, all-ages rows: deaths (race_unknown / all; the infant's race)
    and live births (1 - the seven groups' births / all's; the mother's
    race), and ``unknown_share``, the larger (``rt.mask_unknown_race``'s
    shape). A share on no events is NULL (never masked)."""
    rows = part.filter((pl.col("cause") == "all") & (pl.col(AGE) == "all"))
    wide = rows.group_by("year", "county_fips").agg(
        d_all=pl.col(DEATHS).filter(pl.col("demographic") == "all").first(),
        d_unknown=pl.col(DEATHS)
        .filter(pl.col("demographic") == rt.RACE_UNKNOWN)
        .first(),
        b_all=pl.col(BIRTHS).filter(pl.col("demographic") == "all").first(),
        b_groups=pl.col(BIRTHS)
        .filter(pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS))
        .sum(),
    )
    out = wide.select(
        "year",
        "county_fips",
        pl.when(pl.col("d_all") > 0)
        .then(pl.col("d_unknown") / pl.col("d_all"))
        .alias("deaths_share"),
        pl.when(pl.col("b_all") > 0)
        .then(1 - pl.col("b_groups") / pl.col("b_all"))
        .alias("births_share"),
    )
    return out.with_columns(
        unknown_share=pl.max_horizontal("deaths_share", "births_share")
    )


class RaceMask:
    """Decision 12 (Shane, 2026-10-29; the two-event rule, 2026-10-30),
    applied a year at a time: NULL every known race group's deaths (every
    cause and age) of each place-year whose infant deaths are more than 20%
    of unknown race, its births where its live births are, and its rate
    where either is; the all, sex and race_unknown rows are untouched. Keeps
    the masked place-years and cells (per column, non-NULL before) for the
    manifest and prose."""

    def __init__(self) -> None:
        self.over: list[pl.DataFrame] = []
        self.cells: dict[str, dict[str, dict[int, int]]] = {
            half: {} for half in ("deaths", "births")
        }

    def apply(self, part: pl.DataFrame) -> pl.DataFrame:
        shares = race_unknown_shares(part)
        hit = []
        for half, share, columns in (
            ("deaths", "deaths_share", DEATHS_MASK_COLUMNS),
            ("births", "births_share", BIRTHS_MASK_COLUMNS),
        ):
            part, over, cells = rt.mask_unknown_race(
                part,
                shares.select(
                    "year", "county_fips", pl.col(share).alias("unknown_share")
                ),
                columns=columns,
            )
            hit.append(over.select("year", "county_fips"))
            for col, per_year in cells.items():
                self.cells[half].setdefault(col, {}).update(per_year)
        self.over.append(
            shares.join(
                pl.concat(hit).unique(),
                on=["year", "county_fips"],
                how="semi",
                nulls_equal=True,
            )
        )
        return part

    def record(self, manifest: TransformManifest) -> dict:
        over = pl.concat(self.over, how="vertical")
        for half, reason in (
            ("deaths", DEATHS_MASK_REASON),
            ("births", BIRTHS_MASK_REASON),
        ):
            for col, per_year in self.cells[half].items():
                if per_year:
                    manifest.record_masked(
                        col, sum(per_year.values()), reason, years=sorted(per_year)
                    )
        by_year = dict(over.group_by("year").len().sort("year").iter_rows())
        manifest.notes[rt.UNKNOWN_RACE_NOTE] = {str(y): n for y, n in by_year.items()}
        limit = rt.UNKNOWN_RACE_SHARE_MAX
        by_deaths = (pl.col("deaths_share") > limit).fill_null(False)
        by_births = (pl.col("births_share") > limit).fill_null(False)
        cells: dict[str, int] = {}
        for half in self.cells.values():
            for col, per_year in half.items():
                cells[col] = cells.get(col, 0) + sum(per_year.values())
        # The births half's place-years, listed in the contract for its
        # converse check (the share can't be read back from masked rows), and
        # the births topic's own (round-2 Fix 2).
        births_place_years = [
            [int(y), c]
            for y, c in over.filter(by_births)
            .select("year", "county_fips")
            .sort("year", "county_fips")
            .iter_rows()
        ]
        if len(births_place_years) != bh.RACE_MASK_PLACE_YEARS:
            raise ValueError(
                f"births half: {len(births_place_years)} place-years, the births "
                f"topic's {bh.RACE_MASK_PLACE_YEARS}"
            )
        facts = {
            "place_years": over.height,
            "place_years_by_year": {str(y): n for y, n in by_year.items()},
            "by_deaths": over.filter(by_deaths).height,
            "by_births": over.filter(by_births).height,
            "by_both": over.filter(by_deaths & by_births).height,
            "by_births_only": over.filter(~by_deaths).height,
            "by_deaths_only": over.filter(~by_births).height,
            "births_years": [
                int(over.filter(by_births)["year"].min()),
                int(over.filter(by_births)["year"].max()),
            ],
            "deaths_years": [
                int(over.filter(by_deaths)["year"].min()),
                int(over.filter(by_deaths)["year"].max()),
            ],
            "georgia_years": sorted(
                over.filter(pl.col("county_fips").is_null())["year"].to_list()
            ),
            "first_year": min(by_year) if by_year else None,
            "last_year": max(by_year) if by_year else None,
            "since_2013": sum(n for y, n in by_year.items() if y >= 2013),
            "counties": over["county_fips"].drop_nulls().n_unique(),
            "cells": cells,
            "cells_by_half": {
                half: {c: sum(v.values()) for c, v in cols.items()}
                for half, cols in self.cells.items()
            },
            "births_place_years": births_place_years,
        }
        manifest.add_note("race_mask", facts)
        return facts


def build_gold(
    manifest: TransformManifest, years: tuple[int, ...]
) -> tuple[pl.DataFrame, dict, dict]:
    """Every year read, checked and finished before the next; then, per year,
    the pins (OASIS's figures) are checked and our race mask applied
    (decision 12). Returns gold, the rate codes per year (``{year: {code:
    rows}}``, OASIS's codes before the mask) and the pre-mask facts the prose
    needs (the county race break, read on the all-causes, all-ages rows, and
    the rows with no births and no deaths)."""
    manifest.add_note("cause_hierarchy_oasis_labels", check_page())
    manifest.add_note("cause_groups", GROUPS)
    rules = rt.page_rules(BRONZE_DIR, MODULE)
    fips = rt.county_fips_map(BRONZE_DIR)
    checks: dict[str, int] = {}
    codes: dict[str, dict[str, int]] = {}
    ses: dict[str, dict] = {}
    pins = PINS + RACE_BREAK_PINS + COUNTY_RACE_BREAK_PINS + UNDERREPORT_PINS
    race_mask = RaceMask()
    totals_before: list[pl.DataFrame] = []
    no_births_rows = 0
    parts = []
    for year in years:
        frame, counts = build_year(year, rules, manifest, checks)
        frame, skipped = rt.attach_geography(frame, fips)
        frame = frame.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        record_year(manifest, year, counts, skipped)
        check_ses(year, rules, ses)
        part = finish_year(frame, codes)
        assert_pins(part, [p for p in pins if p["year"] == year])
        totals_before.append(
            part.filter((pl.col("cause") == "all") & (pl.col(AGE) == "all"))
        )
        no_births_rows += part.filter(
            (pl.col(BIRTHS) == 0) & (pl.col(DEATHS) == 0)
        ).height
        part = race_mask.apply(part)
        logger.info(
            f"{year}: {part.height:,} rows from {len(counts.files)} responses "
            f"({counts.bronze_rows:,} decoded rows)"
        )
        parts.append(part)
        del frame, part
        gc.collect()
    manifest.add_note("summary_row_checks", checks)
    manifest.add_note("source_nulls", {RATE: codes})
    manifest.add_note("ses_rates_check", ses)
    manifest.add_note(
        "not_read",
        "Payer: the period module has no payer list (decision 9). The SES "
        "responses are read only for ses_rates_check; their rows stay in bronze.",
    )
    before = {
        **_county_race_break_facts(pl.concat(totals_before, how="vertical")),
        "no_births_rows_before_race_mask": no_births_rows,
        "race_mask": race_mask.record(manifest),
    }
    return pl.concat(parts, how="vertical", rechunk=False), codes, before


def code_totals(codes: dict[str, dict[str, int]]) -> dict[str, int]:
    out: dict[str, int] = {}
    for per in codes.values():
        for code, n in per.items():
            out[code] = out.get(code, 0) + n
    return dict(sorted(out.items(), key=lambda kv: int(kv[0])))


# =============================================================================
# 6. Facts the prose quotes (checked every run)
# =============================================================================

# Race-series breaks quoted in limitations (Georgia, all causes, all ages).
# Deaths carry the infant's race, births the mother's (decision 6).
RACE_BREAK_PINS: list[dict] = [
    _pin(2004, "native_american", **{DEATHS: 13, BIRTHS: 186, RATE: 69.89}),
    _pin(2006, "multiracial", **{BIRTHS: 648}),
    _pin(2007, "multiracial", **{BIRTHS: 3_538}),
    _pin(2008, "multiracial", **{BIRTHS: 6_961}),
    _pin(2007, "white", **{BIRTHS: 66_940}),
    _pin(2008, "white", **{BIRTHS: 57_568}),
]
# OASIS's known data issue: 2010's rate is low from under-reporting
# (KDIInfantMort.html: "6.3 ... expected to be more around 6.5").
UNDERREPORT_PINS: list[dict] = [
    _pin(2009, **{DEATHS: 1_060}),
    _pin(2010, **{DEATHS: 836, RATE: 6.25}),
    _pin(2011, **{DEATHS: 904}),
]
STABLE_FROM = rt.RACE_BREAKS_STABLE_FROM  # 2015, as in the death topics

# Counties break harder and later than Georgia (data-review-claude Fix 1): in
# some county-years most births have no recorded race or ethnicity of the
# mother (mostly ethnicity), so they drop out of every race group's births,
# while the infant's death record keeps its ethnicity: those race-group rates
# run far high. The births topic carries the same caveat (``_births``).
RACE_COUNTY_SETTLED_FROM = 2013  # no county-year above the flag since
UNKNOWN_SHARE_FLAG = 0.25  # share of births without the mother's race/ethnicity
# The counties with the most flagged years (12 each, 2000-2012): the
# Tennessee border.
BORDER_COUNTIES = {"13083": "Dade", "13047": "Catoosa", "13295": "Walker"}
TIFT = "13277"
CATOOSA = "13047"
GWINNETT = "13135"
COUNTY_RACE_BREAK_PINS: list[dict] = [
    # bronze birth_2008_race-eth: Black Not Hispanic 19 of Black 242 (208 of
    # unknown ethnicity); OASIS's own Black (all ethnicities) rate is 20.7.
    _pin(2008, "black", county=TIFT, **{DEATHS: 5, BIRTHS: 19, RATE: 263.16}),
    _pin(2008, county=TIFT, **{DEATHS: 7, BIRTHS: 654}),
    # bronze: White Not Hispanic 191 of White 763 (560 of unknown ethnicity);
    # OASIS's own White (all ethnicities) rate is 7.9.
    _pin(2009, "white", county=CATOOSA, **{DEATHS: 6, BIRTHS: 191, RATE: 31.41}),
    # The highest county rate of any row (data-review-claude Fix 2).
    _pin(
        2004,
        "native_american",
        county=GWINNETT,
        **{DEATHS: 7, BIRTHS: 21, RATE: 333.33},
    ),
]


def _county_race_break_facts(totals: pl.DataFrame) -> dict:
    """County-years whose births are more than :data:`UNKNOWN_SHARE_FLAG`
    without the mother's race or ethnicity (all births minus the seven race
    groups' births; ``totals`` is the cause and age ``all`` rows). Stops
    unless none is from :data:`RACE_COUNTY_SETTLED_FROM` on and the counties
    with the most such years are :data:`BORDER_COUNTIES`, as the prose says."""
    wide = (
        totals.filter(
            pl.col("county_fips").is_not_null()
            & pl.col("demographic").is_in(["all", *rt.KNOWN_RACE_GROUPS])
        )
        .group_by("year", "county_fips")
        .agg(
            all_births=pl.col(BIRTHS).filter(pl.col("demographic") == "all").first(),
            group_births=pl.col(BIRTHS).filter(pl.col("demographic") != "all").sum(),
        )
        .filter(pl.col("all_births") > 0)
        .with_columns(share=1 - pl.col("group_births") / pl.col("all_births"))
    )
    flagged = wide.filter(pl.col("share") > UNKNOWN_SHARE_FLAG)
    late = flagged.filter(pl.col("year") >= RACE_COUNTY_SETTLED_FROM)
    if late.height:
        raise ValueError(
            f"county race break: {late.height} county-years from "
            f"{RACE_COUNTY_SETTLED_FROM} have over {UNKNOWN_SHARE_FLAG:.0%} of "
            "births without race or ethnicity; update the prose"
        )
    per_county = flagged.group_by("county_fips").len()
    most = per_county.filter(pl.col("len") == pl.col("len").max())
    if set(most["county_fips"]) != set(BORDER_COUNTIES):
        raise ValueError(
            "county race break: most-flagged counties "
            f"{sorted(most['county_fips'])}, documented {sorted(BORDER_COUNTIES)}"
        )
    tift = wide.filter((pl.col("county_fips") == TIFT) & (pl.col("year") == 2008))
    settled = wide.filter(pl.col("year") >= RACE_COUNTY_SETTLED_FROM)
    return {
        "county_unknown_flagged": flagged.height,
        "county_unknown_first_year": int(flagged["year"].min()),
        "county_unknown_last_year": int(flagged["year"].max()),
        "county_unknown_counties": per_county.height,
        "county_unknown_border_years": int(most["len"][0]),
        "county_unknown_share_max": round(float(flagged["share"].max()), 3),
        "county_unknown_share_max_settled": round(float(settled["share"].max()), 3),
        "tift_2008_unknown_share": round(float(tift["share"].item()), 3),
    }


def facts(gold: pl.DataFrame, manifest: TransformManifest, before: dict) -> dict:
    """Data-derived figures the prose quotes, on the masked gold (``before``:
    the pins were checked and the county race break read before the race
    mask, in ``build_gold``), checked and put on the manifest."""
    totals = gold.filter((pl.col("cause") == "all") & (pl.col(AGE) == "all"))
    state = totals.filter(pl.col("county_fips").is_null())

    def _series(demographic: str, col: str, first: int, last: int) -> list[int]:
        rows = state.filter(
            (pl.col("demographic") == demographic)
            & pl.col("year").is_between(first, last)
        )
        return [int(rows[col].min()), int(rows[col].max())]

    # County rates on few births (all causes, ages and groups): the highest.
    county = totals.filter(
        pl.col("county_fips").is_not_null() & (pl.col("demographic") == "all")
    )
    top = county.sort(RATE, descending=True, nulls_last=True).row(0, named=True)
    # The highest county rate of any row (any group, cause and age), totals
    # preferred among ties (data-review-claude Fix 2).
    top_any = (
        gold.filter(pl.col("county_fips").is_not_null() & pl.col(RATE).is_not_null())
        .with_columns(
            _detail=(pl.col("cause") != "all").cast(pl.Int8)
            + (pl.col(AGE) != "all").cast(pl.Int8)
        )
        .sort([RATE, "_detail"], descending=[True, False])
        .row(0, named=True)
    )
    # Infant deaths in none of the 4 cause groups (Georgia, all groups, ages).
    ga = gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col("demographic") == "all")
        & (pl.col(AGE) == "all")
    )
    ungrouped = (
        ga.group_by("year")
        .agg(
            total=pl.col(DEATHS).filter(pl.col("cause") == "all").first(),
            groups=pl.col(DEATHS).filter(pl.col("cause").is_in(list(GROUPS))).sum(),
        )
        .with_columns(share=(pl.col("total") - pl.col("groups")) / pl.col("total"))
    )
    rows_with_deaths = gold.filter(
        (pl.col(DEATHS) > 0) & (pl.col("demographic") != rt.RACE_UNKNOWN)
    )
    masked = sum(
        int(e["count"])
        for e in manifest.masked_values
        if e["column"] == RATE and e["reason"] == inf.NO_BIRTHS_REASON
    )
    no_births = gold.filter((pl.col(BIRTHS) == 0) & (pl.col(DEATHS) == 0))
    if (
        no_births.filter(pl.col(RATE).is_not_null()).height
        or masked != before["no_births_rows_before_race_mask"]
    ):
        raise ValueError(
            f"no-births mask: manifest {masked}, gold "
            f"{before['no_births_rows_before_race_mask']} rows with no births and "
            "no deaths"
        )
    out = {
        "georgia_2024": GA_2024,
        "georgia_2025": GA_2025,
        "fulton_2024": FULTON_2024,
        "georgia_rate_range": [
            round(float(state.filter(pl.col("demographic") == "all")[RATE].min()), 2),
            round(float(state.filter(pl.col("demographic") == "all")[RATE].max()), 2),
        ],
        "native_american_deaths_2000_2005": _series(
            "native_american", DEATHS, 2000, 2005
        ),
        "native_american_deaths_since_2010": _series(
            "native_american", DEATHS, 2010, EXPECTED_YEARS[-1]
        ),
        "multiracial_births_2000_2006": _series("multiracial", BIRTHS, 2000, 2006),
        "race_unknown_deaths_2000_2006": _series(rt.RACE_UNKNOWN, DEATHS, 2000, 2006),
        "race_unknown_deaths_max_since_2007": _series(
            rt.RACE_UNKNOWN, DEATHS, 2007, EXPECTED_YEARS[-1]
        )[1],
        "ungrouped_share_range": [
            round(float(ungrouped["share"].min()), 3),
            round(float(ungrouped["share"].max()), 3),
        ],
        "ungrouped_2024": int(
            ungrouped.filter(pl.col("year") == 2024)
            .select(pl.col("total") - pl.col("groups"))
            .item()
        ),
        "rows_with_deaths": rows_with_deaths.height,
        "rows_with_deaths_without_rate": rows_with_deaths[RATE].null_count(),
        "rows_with_deaths_and_no_births": gold.filter(
            (pl.col(DEATHS) > 0) & (pl.col(BIRTHS) == 0)
        ).height,
        "no_births_masked": masked,
        "highest_county_rate": {
            k: top[k] for k in ("year", "county_fips", RATE, DEATHS, BIRTHS)
        },
        "highest_county_rate_any_row": {
            k: top_any[k]
            for k in ("year", "county_fips", "demographic", RATE, DEATHS, BIRTHS)
        },
        **before,
    }
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 7. Contract prose
# =============================================================================

TITLE = "Infant Deaths and Infant Mortality Rates"
SUMMARY = (
    "Infant deaths and death rates per 1,000 live births by age at death "
    "(neonatal, postneonatal), cause, race and ethnicity, and sex, Georgia and "
    f"its counties, {YEARS_TEXT} (DPH OASIS)."
)
SOURCE_URL = "https://oasis.state.ga.us/dtt/infantmortality"


def description_text() -> str:
    return (
        "Deaths of Georgia infants (under 1 year) by year of death, Georgia and "
        f"each of its 159 counties, {YEARS_TEXT}, from Georgia DPH OASIS: the "
        "death rate per 1,000 live births (key metric; at age_at_death = 'all' "
        "and cause = 'all' it is the infant mortality rate), the number of "
        "deaths and the live births of the same year it divides by. By age at "
        "death (all; neonatal, 0-27 days, split into early neonatal, 0-6 days, "
        "and late neonatal, 7-27 days; postneonatal, 28-364 days), by OASIS's "
        "infant cause list (4 nested groups: fetal and infant conditions, birth "
        "defects, SIDS, external causes, and 14 causes within them), overall, by "
        "race and ethnicity and by sex. Deaths are counted by year of death "
        "(period rates); the birth-cohort module, by year of birth, is a "
        "different set of deaths: never mix the two."
    )


def _any_row(f: dict) -> str:
    """The highest county rate of any row, worded (data-review-claude Fix 2)."""
    a = f["highest_county_rate_any_row"]
    return (
        f"{a[RATE]:.1f} (county {a['county_fips']}, {a['year']}, "
        f"{a['demographic']}: {a[DEATHS]} deaths, {a[BIRTHS]} births)"
    )


def _county_race_break_prose(f: dict) -> str:
    """Counties break harder and for longer than Georgia (data-review-claude
    Fix 1), from the facts and :data:`COUNTY_RACE_BREAK_PINS`."""
    pin = {
        (p["county_fips"], p["year"], p["demographic"]): p
        for p in COUNTY_RACE_BREAK_PINS
    }
    tift = pin[(TIFT, 2008, "black")]
    catoosa = pin[(CATOOSA, 2009, "white")]
    border = ", ".join(list(BORDER_COUNTIES.values())[:-1])
    border += f" and {list(BORDER_COUNTIES.values())[-1]}"
    return (
        "Counties break harder and for longer: in "
        f"{f['county_unknown_flagged']} county-years of "
        f"{f['county_unknown_first_year']}-{f['county_unknown_last_year']} (none "
        f"since; {f['county_unknown_counties']} counties, most often {border} on "
        f"the Tennessee border, {f['county_unknown_border_years']} years each, and "
        f"Tift and nearby counties from 2007) more than {UNKNOWN_SHARE_FLAG:.0%} of "
        "births have no recorded race or ethnicity of the mother, up to "
        f"{f['county_unknown_share_max']:.0%}. Those births drop out of every race "
        "group's num_births while the infant's death record keeps its ethnicity, "
        "so those counties' race-group rates run far high: Tift's black rate in "
        f"2008 is {tift[RATE]:.1f} ({tift[DEATHS]} deaths on {tift[BIRTHS]} births "
        f"to non-Hispanic black mothers, when {f['tift_2008_unknown_share']:.0%} of "
        "its births had no recorded race or ethnicity), and Catoosa's white rate "
        f"in 2009 is {catoosa[RATE]:.1f} ({catoosa[DEATHS]} deaths, "
        f"{catoosa[BIRTHS]} births), as OASIS publishes them; those county-years' "
        "race-group births and rates are NULL here, their deaths served (our "
        "mask, below). Compare a county's "
        f"race-group rates over time from {RACE_COUNTY_SETTLED_FROM} only (its "
        "share of births without race or ethnicity has been at most "
        f"{f['county_unknown_share_max_settled']:.0%} since). "
        f"{race_mask_sentence(f)}"
    )


def race_mask_sentence(f: dict) -> str:
    """Decision 12 in ``limitations``: the two-event rule."""
    m = f["race_mask"]
    return (
        "The rate counts two recorded events, each with its own race, so our "
        "mask (OASIS's own 20% threshold for missing items) measures the "
        "unknown share on each, on the place-year's all-causes, all-ages rows: "
        "where race or ethnicity is unknown for more than 20% of a place-year's "
        "infant deaths (the infant's), every race group's deaths for that place "
        "and year, every cause and age, are NULL; where the mother's is unknown "
        "for more than 20% of its live births (the county-years the births "
        "topic masks), every race group's births are; and the rate is NULL "
        "where either count is. Each group's count would miss its share of the "
        "unknowns, so its rate follows the recording. A place-year with no "
        "infant deaths has no deaths' share: its 0 deaths stay. The all, male, "
        "female and race_unknown rows are kept. That covers "
        f"{m['place_years']:,} place-years ({m['first_year']}-{m['last_year']}, "
        f"{m['counties']} counties, {m['since_2013']} of them from 2013; never "
        f"Georgia): {m['by_deaths']:,} on the deaths' share (often a county's "
        f"few deaths; {m['by_deaths_only']:,} of them keep their births) and "
        f"{m['by_births']:,} on the births' ({m['by_births_only']:,} keep their "
        "deaths)."
    )


def race_mask_meaning(f: dict, column: str = RATE) -> str:
    """Decision 12 in a column's ``null_meaning`` (the two-event rule:
    deaths by the deaths' share, births by the births', the rate by
    either)."""
    m = f["race_mask"]
    if column == DEATHS:
        return (
            " NULL on every race group's row (every cause and age) of a "
            "place-year whose infant deaths are more than 20% race_unknown (our "
            f"mask; {m['by_deaths']:,} place-years)."
        )
    if column == BIRTHS:
        return (
            " NULL on every race group's row of a place-year whose live births "
            "are more than 20% of unknown race or ethnicity of the mother (our "
            f"mask; {m['by_births']:,} place-years, those the births topic "
            "masks)."
        )
    return (
        " NULL on every race group's row (every cause and age) of a place-year "
        "whose infant deaths are more than 20% race_unknown or whose live births "
        "are more than 20% of unknown race or ethnicity of the mother, with the "
        f"count our mask NULLs ({m['place_years']:,} place-years)."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    without = f["rows_with_deaths_without_rate"] / f["rows_with_deaths"]
    na_lo, na_hi = f["native_american_deaths_2000_2005"]
    na_since = f["native_american_deaths_since_2010"][1]
    mr_lo, mr_hi = f["multiracial_births_2000_2006"]
    ru_lo, ru_hi = f["race_unknown_deaths_2000_2006"]
    pin = {(p["year"], p["demographic"]): p for p in RACE_BREAK_PINS + UNDERREPORT_PINS}
    top = f["highest_county_rate"]
    lo_share, hi_share = f["ungrouped_share_range"]
    return (
        "Infant deaths (under 1 year) by year of death and county of residence; "
        "rates are per 1,000 live births. OASIS withholds "
        "rates on 1-4 deaths (NULL here). Race-group rates divide deaths by the "
        "infant's race (death record) by births by the mother's race (birth "
        f"record); race series break before {STABLE_FROM}; race-group deaths or "
        "births are NULL where over 20% of the place-year's lack race, rates "
        "with either (our mask). Sex rows have no births count. "
        "OASIS says 2010's rate is low from under-reporting. "
        # --- after Data Talk's cut ---
        "Age at death nests: all = neonatal + postneonatal and neonatal = "
        "early_neonatal + late_neonatal, so never add neonatal to its parts. "
        "Causes nest: each of the 4 groups contains the causes listed in it and "
        "all is every infant death, so never add causes together; the listed "
        "causes never add up to their group, and the groups leave "
        f"{lo_share:.0%}-{hi_share:.0%} of Georgia's infant deaths a year in none "
        f"of them ({f['ungrouped_2024']} of {GA_2024[DEATHS]} in 2024: infections, "
        "respiratory and circulatory diseases, ill-defined causes other than "
        "SIDS and others). num_births is OASIS's births module's count for the "
        "place, year and group (all, and the seven race groups by the mother's "
        f"race and ethnicity), the denominator of every rate ({DEATHS} x 1,000 / "
        f"{BIRTHS} reproduces each published rate), repeated on every cause and "
        "age row. A period rate: deaths and births of the same calendar year, "
        "so a death in January may be of a baby born the year before. Male and "
        "female rates are OASIS's, per 1,000 births of that sex, but OASIS "
        "publishes no births by sex (its births module has no sex breakdown), so "
        "num_births is NULL there and male or female rates cannot be pooled "
        "across places. race_unknown is our calculation, all minus the seven race "
        "groups (unknown ethnicity, or non-Hispanic of unknown race): deaths "
        "only, no births or rate. Deaths carry the infant's race and ethnicity "
        "from the death certificate (OASIS's infant deaths equal its mortality "
        "module's deaths under age 1 in every race, ethnicity and sex cell, "
        "checked every year), while births, the denominator, carry the "
        "mother's (OASIS's known data issues: imputing the mother's race in "
        "birth data lowered the white infant mortality rate), so a race group's "
        "rate can be biased where the two differ, as for multiracial infants; "
        f"{f['rows_with_deaths_and_no_births']:,} rows ({YEARS_TEXT}) have deaths "
        "but no births in the group (all with 1-4 deaths, so no rate). "
        f"{rt.RACE_SENTENCE.split(' race_unknown is our calculation')[0]} "
        "The smaller groups' series break in ways that look like recording "
        f"changes (our reading): native_american deaths were {na_lo}-{na_hi} a "
        "year in 2000-2005 on about 200 births (a rate of "
        f"{pin[(2004, 'native_american')][RATE]:.1f} in 2004), and at most {na_since} "
        "since 2010, the break the mortality module shows; births to "
        f"multiracial mothers were {mr_lo}-{mr_hi} a year in 2000-2006, then "
        f"{pin[(2007, 'multiracial')][BIRTHS]:,} in 2007 and "
        f"{pin[(2008, 'multiracial')][BIRTHS]:,} in 2008, while births to white "
        f"mothers fell from {pin[(2007, 'white')][BIRTHS]:,} to "
        f"{pin[(2008, 'white')][BIRTHS]:,} (probably the revised birth "
        "certificate Georgia introduced in mid-2007, which OASIS links to more "
        "births of unknown race; our reading); and "
        f"{ru_lo}-{ru_hi} infant deaths a year in 2000-2006 are race_unknown, "
        f"against at most {f['race_unknown_deaths_max_since_2007']} since. OASIS "
        "also cautions that Hispanic ethnicity in birth data from 2008 may be "
        "misreported. Don't read the small groups' changes before "
        f"{STABLE_FROM} as trends. {_county_race_break_prose(f)} OASIS's known "
        "data issues say 2010's infant "
        "mortality rate (6.3) is low from under-reporting and should be about "
        f"6.5: Georgia's infant deaths were {pin[(2009, 'all')][DEATHS]:,} in "
        f"2009, {pin[(2010, 'all')][DEATHS]:,} in 2010 and "
        f"{pin[(2011, 'all')][DEATHS]:,} in 2011. Rates on few births swing "
        "widely: the highest county infant mortality rate (all groups) is "
        f"{top[RATE]:.1f} (county {top['county_fips']}, {top['year']}: "
        f"{top[DEATHS]} deaths, {top[BIRTHS]} births), and the highest county "
        f"rate of any row is {_any_row(f)}. {without:.0%} of rows with at least "
        "one death "
        "have no rate (1-4 deaths in small counties, groups and causes, or a "
        "race group's births our mask NULLs). "
        "OASIS publishes every count, however small, and withholds rates on 1-4 "
        "deaths (NULL here); the platform adds no small-cell suppression of its "
        "own (its race mask is a quality mask) and never recomputes a withheld "
        f"rate. {inf.NO_BIRTHS_SENTENCE} Deaths are "
        "placed by county of residence (not where the death occurred). Counties "
        "add up to Georgia, in deaths and births, and the race groups (with "
        "race_unknown) and the sexes to all in deaths, except a race group's in "
        "the place-years our race mask NULLs it: there a race group's counties "
        "fall short of Georgia's row. Not served: OASIS's "
        "SES-vulnerability rows (in this module its SES rates divide by the SES "
        "group's own births, but the platform's demographics have no SES "
        "category yet), and the percent measures; this module has no payer "
        f"list. {EXPECTED_YEARS[-1]} is the newest year. tract_geoid is always "
        "NULL."
    )


USAGE = (
    "For the infant mortality rate pin age_at_death = 'all', cause = 'all' and "
    f"demographic = 'all' and read {RATE}; follow it over time or compare "
    "places. For neonatal or postneonatal mortality pin that age_at_death. "
    f"Combine places (or years) by adding the counts: SUM({DEATHS}) * 1000 / "
    f"SUM({BIRTHS}) within one cause, age at death and group (never to rebuild "
    "a withheld rate); never for male or female rows (no births). For a "
    "race group, pool only rows that carry both counts (the race mask NULLs "
    "one or both in some county-years, so a race group's sums across counties "
    "skip them). Causes "
    "and ages nest and births repeat on every cause and age row, so never sum "
    "across causes or ages (early_neonatal + late_neonatal + postneonatal "
    "deaths do add to all). Compare causes only within one level: the 4 groups "
    "with each other, or the causes listed in one group. Read directly with "
    "DuckDB over Parquet."
)


def column_specs(codes: dict[str, int], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    top = f["highest_county_rate"]
    ga24 = f["georgia_2024"]
    ages = "; ".join(f"{a.code} ({a.ages})" for a in inf.AGES)
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2024,
            "description": (
                f"Calendar year of death, {YEARS_TEXT}; births are those of the "
                "same calendar year (a period rate)."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": FULTON,
            "description": (
                "5-digit FIPS of the county of residence (FK to the counties "
                "dimension); NULL on Georgia's statewide row."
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
                "Other Pacific Islander) and multiracial, plus race_unknown (our "
                "calculation: all minus those seven; deaths only); gender male "
                "and female (the infant's sex). Deaths carry the infant's race "
                "and ethnicity from the death certificate; births carry the "
                "mother's. The race groups' deaths add up to all, except in the "
                "place-years our race mask NULLs them, and so do male and "
                "female."
            ),
        },
        {
            "name": "cause",
            "type": "string",
            "nullable": False,
            "example": "all",
            "validValues": CAUSES.valid_values,
            "short_description": "OASIS infant cause of death (nested)",
            "description": inf.cause_description(CAUSES),
        },
        {
            "name": AGE,
            "type": "string",
            "nullable": False,
            "example": "all",
            "validValues": inf.AGE_VALUES,
            "short_description": "Infant's age at death (nested periods)",
            "description": (
                f"The infant's age at death, OASIS's periods: {ages}. all = "
                "neonatal + postneonatal and neonatal = early_neonatal + "
                "late_neonatal, so never add neonatal to its parts; every period "
                "is per 1,000 live births. all is the infant mortality rate's "
                f"deaths. Definitions: {inf.DEFINITIONS_URL}."
            ),
        },
        {
            "name": RATE,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "short_description": "Deaths per 1,000 live births",
            "null_meaning": inf.rate_null_meaning(
                codes,
                f["no_births_masked"],
                unknown_births=(
                    "Male and female rows have OASIS's rate (per 1,000 births of "
                    "that sex) where published, though their births are NULL. "
                    "The no-births rows are counted before the race mask, which "
                    "NULLs some of their births."
                ),
            )
            + race_mask_meaning(f),
            "description": (
                "Infant deaths at the row's age at death per 1,000 live births "
                f"of the place, year and group ({DEATHS} x 1,000 / {BIRTHS}, "
                "OASIS's rate, reproduced on every row whose births are known); "
                "at age_at_death = 'all' and cause = 'all' it is the infant "
                "mortality rate. Combine places as SUM(num_deaths) * 1000 / "
                "SUM(num_births) over rows where both are published (the race "
                "mask NULLs one or the other on a race group's rows in some "
                "county-years); never add or average it across rows. 0 where "
                "there were no deaths; NULL on 1-4 deaths (withheld) or no "
                f"births. Georgia 2024: {ga24[RATE]} ({ga24[DEATHS]} deaths, "
                f"{ga24[BIRTHS]:,} births). The highest county infant mortality "
                f"rate (all groups), {top[RATE]:.1f} (county {top['county_fips']}, "
                f"{top['year']}: {top[DEATHS]} deaths, {top[BIRTHS]} births), and "
                f"the highest county rate of any row, {_any_row(f)}, are preserved "
                "as published: rates on few births."
            ),
        },
        {
            "name": DEATHS,
            "type": "int64",
            "unit": "count",
            # Decision 12 NULLs race groups' counts.
            "nullable": True,
            "metric_component": "numerator",
            "null_meaning": race_mask_meaning(f, DEATHS).strip()
            + " The all, male, female and race_unknown rows always carry it.",
            "description": (
                "Infant deaths of residents of the place and group at the row's "
                "age at death and cause. OASIS publishes every count, however "
                "small. Causes and ages nest, so never sum across "
                "them. race_unknown is our subtraction from OASIS's counts. "
                f"Georgia 2024, all causes and ages: {ga24[DEATHS]}."
            ),
        },
        {
            "name": BIRTHS,
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "null_meaning": (
                "NULL on male and female rows (OASIS publishes no births by sex) "
                "and on race_unknown rows (our residual of deaths only)."
                + race_mask_meaning(f, BIRTHS)
            ),
            "description": (
                "Live births of the place and group in the same calendar year "
                "(OASIS's births module; the race groups by the mother's race "
                "and ethnicity), the rate's denominator. The same on every cause "
                "and age row of a place and group, so never sum it across them. "
                "0 where the group had no births, whose rate is then NULL. "
                f"Georgia 2024: {ga24[BIRTHS]:,}."
            ),
        },
    ]


# =============================================================================
# 8. Quality checks (§15b)
# =============================================================================


def _partition_check(name: str, parts: list[str], description: str) -> dict:
    """Deaths of ``parts`` (demographics) add to the ``all`` row's deaths,
    where every part is published (the race mask NULLs race groups)."""
    in_list = ", ".join(f"'{p}'" for p in parts)
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, county_fips, cause, {AGE}, "
            f"SUM(CASE WHEN demographic = 'all' THEN {DEATHS} END) AS total, "
            f"SUM(CASE WHEN demographic IN ({in_list}) THEN {DEATHS} END) AS parts, "
            f"COUNT(CASE WHEN demographic IN ({in_list}) THEN 1 END) AS n, "
            f"COUNT(CASE WHEN demographic IN ({in_list}) THEN {DEATHS} END) AS k "
            f"FROM {{object}} GROUP BY year, county_fips, cause, {AGE}) "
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
            f"SELECT COUNT(*) FROM (SELECT year, demographic, cause, {AGE}, "
            f"SUM(CASE WHEN county_fips IS NULL THEN {col} END) AS state, "
            f"SUM(CASE WHEN county_fips IS NOT NULL THEN {col} END) AS counties, "
            f"COUNT(CASE WHEN county_fips IS NOT NULL AND {col} IS NULL THEN 1 "
            f"END) AS masked FROM {{object}} WHERE {where} GROUP BY year, "
            f"demographic, cause, {AGE}) WHERE masked = 0 AND (state IS NULL OR "
            "counties IS NULL OR state <> counties)"
        ),
        "mustBe": 0,
    }


def race_mask_together_check() -> dict:
    """Decision 12 on gold: each count is masked on all of a place-year's
    race-group rows (every cause and age) or on none, and the rate is NULL
    wherever either count is."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    rows = len(rt.KNOWN_RACE_GROUPS) * len(CAUSES.codes) * len(inf.AGES)
    return {
        "name": "race_groups_masked_together",
        "description": (
            "Where the race mask NULLs a count (deaths or births), it NULLs it "
            "on every race group's row of the place-year, every cause and age, "
            "none or all of them, and the rate is NULL wherever either count is."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, COUNT(*) - "
            f"COUNT({DEATHS}) AS masked_d, COUNT(*) - COUNT({BIRTHS}) AS masked_b, "
            f"SUM(CASE WHEN ({DEATHS} IS NULL OR {BIRTHS} IS NULL) AND {RATE} IS "
            "NOT NULL THEN 1 ELSE 0 END) AS partial FROM {object} WHERE "
            f"demographic IN ({groups}) GROUP BY year, county_fips) WHERE masked_d "
            f"NOT IN (0, {rows}) OR masked_b NOT IN (0, {rows}) OR partial > 0"
        ),
        "mustBe": 0,
    }


def deaths_null_check() -> dict:
    """The deaths' half, converse (the all and race_unknown deaths are never
    masked, so the share is read back on every place-year): a race group's
    deaths are NULL only where the place-year's infant deaths are more than
    20% race_unknown."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    return {
        "name": "deaths_null_only_where_deaths_mostly_unknown",
        "description": (
            f"{DEATHS} is NULL only on a race group's row of a place-year whose "
            "infant deaths (all causes and ages) are more than 20% race_unknown "
            "(our mask); a place-year with no infant deaths keeps its 0s."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} f LEFT JOIN (SELECT year, county_fips, "
            f"MAX(CASE WHEN demographic = 'all' THEN {DEATHS} END) AS d_all, "
            f"MAX(CASE WHEN demographic = '{rt.RACE_UNKNOWN}' THEN {DEATHS} END) AS "
            f"d_unknown FROM {{object}} WHERE cause = 'all' AND {AGE} = 'all' GROUP "
            "BY year, county_fips) t ON f.year = t.year AND f.county_fips IS NOT "
            f"DISTINCT FROM t.county_fips WHERE f.{DEATHS} IS NULL AND NOT "
            f"(f.demographic IN ({groups}) AND t.d_all > 0 AND t.d_unknown * 5 > "
            "t.d_all)"
        ),
        "mustBe": 0,
    }


def births_half_check() -> dict:
    """The births' half (data-review-claude Fix 1): where a place-year's race
    groups carry births, the mother's race or ethnicity is unknown for at
    most 20% of its live births (testable wherever the births are
    published, which is where a violation would show)."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    return {
        "name": "race_groups_masked_where_births_mostly_unknown",
        "description": (
            "No race group's births where the mother's race or ethnicity is "
            "unknown for more than 20% of the place-year's live births (all "
            "births minus the seven groups'; our mask)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, "
            f"MAX(CASE WHEN demographic = 'all' THEN {BIRTHS} END) AS b_all, "
            f"SUM(CASE WHEN demographic IN ({groups}) THEN {BIRTHS} END) AS b_grp, "
            f"COUNT(CASE WHEN demographic IN ({groups}) THEN {BIRTHS} END) AS k "
            f"FROM {{object}} WHERE cause = 'all' AND {AGE} = 'all' GROUP BY year, "
            "county_fips) WHERE k > 0 AND b_all > 0 AND (b_all - b_grp) * 5 > b_all"
        ),
        "mustBe": 0,
    }


def births_null_check(f: dict) -> dict:
    """The births' half, converse (round-2 Fix 2, 2026-10-30): a race group's
    births are NULL exactly on the place-years the births' share masked,
    listed here because the share cannot be read back from masked rows (the
    YPLL topics' pattern); the births topic's 97 (checked every run)."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    masked = f["race_mask"]["births_place_years"]
    return {
        "name": "births_null_only_where_births_mostly_unknown",
        "description": (
            f"A race group's {BIRTHS} is NULL exactly on the {len(masked)} "
            "place-years whose live births are more than 20% of unknown race or "
            "ethnicity of the mother (our mask; the births topic's county-years, "
            "listed here because the share cannot be read back from the masked "
            "rows), every cause and age, and published everywhere else."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} f LEFT JOIN "
            f"{bh.masked_place_years_sql(masked)} ON f.year = m.y AND "
            f"f.county_fips IS NOT DISTINCT FROM m.c WHERE f.demographic IN "
            f"({groups}) AND ((f.{BIRTHS} IS NULL) <> (m.y IS NOT NULL))"
        ),
        "mustBe": 0,
    }


def county_bounded_checks() -> list[dict]:
    """Round-2 Fix 4: the race groups' county sums the add-up checks skip
    where the race mask NULLs a county, bounded (``_births``' shared form):
    deaths by the masked counties' known-race deaths of the same cause and
    age, births by their all-group births."""
    return [
        bh.race_counties_bounded_check(
            DEATHS,
            name="race_group_counties_bounded_by_georgia",
            description=(
                "For each race group, year, cause and age at death: Georgia's "
                "deaths minus the counties' published ones lie between 0 and the "
                "masked counties' deaths of known race (all minus race_unknown), "
                "so 0 where the race mask NULLs no county's deaths: there the "
                "race groups' counties add up to Georgia."
            ),
            grain=("cause", AGE),
        ),
        bh.race_counties_bounded_check(
            BIRTHS,
            name="race_group_county_births_bounded_by_georgia",
            description=(
                "For each race group and year: Georgia's births minus the "
                "counties' published ones lie between 0 and the masked counties' "
                "births (all groups), so 0 where the race mask NULLs no county's "
                "births: there the race groups' county births add up to "
                "Georgia's."
            ),
            where=f"cause = 'all' AND {AGE} = 'all'",
            cap=f"MAX(CASE WHEN demographic = 'all' THEN {BIRTHS} END)",
        ),
    ]


def quality_checks(f: dict) -> list[dict]:
    known = list(rt.KNOWN_RACE_GROUPS)
    no_births = ", ".join(f"'{g}'" for g in NO_BIRTHS_GROUPS)
    return [
        inf.rate_check(),
        {
            "name": "rate_withheld_on_1_to_4_deaths",
            "description": "OASIS withholds rates on 1-4 deaths: the rate is NULL.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {DEATHS} BETWEEN 1 AND 4 "
                f"AND {RATE} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "rate_published_unless_withheld",
            "description": (
                "Every row but race_unknown has a rate unless it has 1-4 deaths, "
                "no births, or a count the race mask NULLs (OASIS uses no other "
                "code in this module)."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {RATE} IS NULL AND "
                f"demographic <> '{rt.RACE_UNKNOWN}' AND {DEATHS} IS NOT NULL AND "
                f"{DEATHS} NOT BETWEEN 1 AND 4 AND COALESCE({BIRTHS}, -1) <> 0 AND "
                f"NOT (demographic IN ({', '.join(repr(g) for g in known)}) AND "
                f"{BIRTHS} IS NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "zero_deaths_zero_rate",
            "description": (
                "A group with no deaths has a rate of 0 where published; where "
                "it had no births the rate is NULL (no_rate_without_births)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {DEATHS} = 0 AND "
                f"COALESCE({RATE}, 0) <> 0"
            ),
            "mustBe": 0,
        },
        inf.no_births_check(),
        {
            "name": "births_null_exactly_on_sex_and_race_unknown",
            "description": (
                f"{BIRTHS} is NULL on every male, female and race_unknown row (no "
                "published births), and elsewhere only on a race group's rows "
                "the race mask NULLs (all or none of a place-year's: "
                "race_groups_masked_together); present on every other row."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE "
                f"(demographic IN ({no_births}) AND {BIRTHS} IS NOT NULL) OR "
                f"({BIRTHS} IS NULL AND demographic NOT IN ({no_births}) AND "
                f"demographic NOT IN ({', '.join(repr(g) for g in known)}))"
            ),
            "mustBe": 0,
        },
        {
            "name": "race_unknown_has_no_rate",
            "description": "race_unknown is a count of deaths only: no rate.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE demographic = "
                f"'{rt.RACE_UNKNOWN}' AND {RATE} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "births_same_on_every_cause_and_age",
            "description": (
                f"{BIRTHS} is the place and group's, the same on every cause and "
                "age at death."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, "
                f"COUNT(DISTINCT {BIRTHS}) AS n FROM {{object}} "
                "GROUP BY year, county_fips, demographic) WHERE n > 1"
            ),
            "mustBe": 0,
        },
        inf.age_identity_check(),
        *inf.cause_hierarchy_checks(CAUSES),
        _partition_check(
            "race_groups_add_to_all",
            [*known, rt.RACE_UNKNOWN],
            "The seven race groups plus race_unknown add up to all (deaths; where "
            "every group's is published: the race mask NULLs them).",
        ),
        _partition_check(
            "sexes_add_to_all",
            list(rt.SEX_GROUPS),
            "male + female = all (deaths; OASIS has no unknown sex).",
        ),
        {
            "name": "race_group_births_within_all",
            "description": (
                "The seven race groups' births add to no more than all's (the "
                "rest are births to mothers of unknown race or ethnicity)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, "
                f"MAX(CASE WHEN demographic = 'all' THEN {BIRTHS} END) AS total, "
                f"SUM(CASE WHEN demographic IN ({', '.join(repr(g) for g in known)}) "
                f"AND cause = 'all' AND {AGE} = 'all' THEN {BIRTHS} END) AS parts "
                "FROM {object} GROUP BY year, county_fips) "
                "WHERE total IS NULL OR parts > total"
            ),
            "mustBe": 0,
        },
        _counties_add_up(
            "counties_add_to_georgia",
            DEATHS,
            "TRUE",
            "County deaths add up to Georgia's row (where every county's is "
            "published: the race mask NULLs race groups; "
            "race_group_counties_bounded_by_georgia bounds those).",
        ),
        rt.unknown_race_check(
            DEATHS,
            list(DEATHS_MASK_COLUMNS),
            total_where=f"cause = 'all' AND {AGE} = 'all'",
        )
        | {
            "description": (
                "No race group's deaths or rate where the place-year's infant "
                "deaths (all causes and ages) are more than 20% race_unknown (our "
                "mask; the births' half: "
                "race_groups_masked_where_births_mostly_unknown)."
            )
        },
        deaths_null_check(),
        births_half_check(),
        births_null_check(f),
        race_mask_together_check(),
        _counties_add_up(
            "county_births_add_to_georgia",
            BIRTHS,
            f"demographic NOT IN ({no_births})",
            "County births add up to Georgia's for every group with births "
            "(where every county's is published: the race mask NULLs race "
            "groups' in some county-years, skipped; "
            "race_group_county_births_bounded_by_georgia bounds those), so there "
            "the pooled rate of all counties is Georgia's.",
        ),
        *county_bounded_checks(),
        {
            "name": "full_grid_every_year",
            "description": (
                f"Every year has {NUM_PLACES} places x {len(rt.DEMOGRAPHICS)} "
                f"groups x {len(CAUSES.codes)} causes x {len(inf.AGES)} ages = "
                f"{ROWS_PER_YEAR:,} rows."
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


def emit_contract(codes: dict[str, int], f: dict) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(),
        title=TITLE,
        summary=SUMMARY,
        columns=column_specs(codes, f),
        source=(
            f"{rt.SOURCE}, Infant Mortality (by year of death); births: OASIS "
            "Births module"
        ),
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations_text(f),
        usage=USAGE,
        quality_checks=quality_checks(f),
        # OASIS withholds rates (never counts): NULL means withheld or not
        # computable; a 0 count is a real zero (OASIS's null cell).
        suppressed_to_null=True,
        zero_is_real=True,
        pooled_min_count=rt.pooled_min_count("deaths"),
        non_additive=[
            {
                "column": "cause",
                "reason": (
                    "Causes nest: each of the 4 groups contains the causes "
                    "listed in it and all contains every infant death, so deaths "
                    "summed across causes count the same deaths more than once; "
                    f"{BIRTHS} is the place and group's births, repeated on every "
                    "cause row."
                ),
            },
            {
                "column": AGE,
                "reason": (
                    "Ages nest: all = neonatal + postneonatal and neonatal = "
                    "early_neonatal + late_neonatal, so deaths summed across ages "
                    "with neonatal count the same deaths twice (early_neonatal + "
                    "late_neonatal + postneonatal do add to all); "
                    f"{BIRTHS} is the same live births on every age row."
                ),
            },
        ],
        search_aliases={
            "en": [
                "infant mortality",
                "babies dying",
                "baby deaths",
                "newborn deaths",
                "SIDS",
                "sudden infant death",
                "neonatal deaths",
                "infant death rate",
                "birth defect deaths",
                "deaths before age one",
            ],
            "es": [
                "mortalidad infantil",
                "muerte infantil",
                "muertes de bebés",
                "bebés que mueren",
                "muertes neonatales",
                "muerte súbita del lactante",
                "defunciones infantiles",
                "SMSL",
                "muertes de recién nacidos",
                "muertes antes del año",
            ],
        },
    )


# =============================================================================
# 9. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    years = rt.check_bronze_years(SPEC, EXPECTED_YEARS)
    combined, codes_by_year, before = build_gold(manifest, years)
    # The §4b mask (no rate on no births) ran in build_year and is on the
    # manifest per year; nothing else is impossible on the rate's scale: the
    # decoder's negative-value guard and the rate proof stop otherwise.
    # Both notes feed the second stage (emit_and_validate).
    manifest.add_note("code_totals", {RATE: code_totals(codes_by_year)})
    facts(combined, manifest, before)  # note ``prose_facts``

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "demographic", "cause", AGE])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    bh.export_by_year(combined, GOLD_DIR, LAYOUT, years)
    manifest.write(GOLD_DIR)
    logger.info(f"{TOPIC} gold written: {combined.height:,} rows")

    # Emit the contract and validate in a fresh process image (same PID, so
    # the exit status is the validator's). The build leaves about 1.2 GB
    # allocated that polars never hands back, and the emitter plus validator
    # need 2.9 GB on 4.35 million rows: in one process the run peaked at
    # 3.5 GB. The second stage reads the rate codes and the prose facts
    # back from the manifest just written (notes ``code_totals`` and
    # ``prose_facts``).
    logging.shutdown()
    sys.stdout.flush()
    sys.stderr.flush()
    os.execv(sys.executable, [sys.executable, "-m", __spec__.name, EMIT_FLAG])


EMIT_FLAG = "--emit-and-validate"


def emit_and_validate() -> None:
    """Second stage of ``main``: emit the contract, then validate (always last)."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    notes = json.loads((GOLD_DIR / "_transform_manifest.json").read_text())["notes"]
    emit_contract(notes["code_totals"][RATE], notes["prose_facts"])
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete")


if __name__ == "__main__":
    if EMIT_FLAG in sys.argv[1:]:
        emit_and_validate()
    else:
        main()

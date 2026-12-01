"""Transform OASIS Fetal Deaths into fetal_deaths.

Fetal deaths (stillbirths) at 20 or more weeks of gestation to Georgia-resident
mothers, by the mother's county of residence, Georgia and its 159 counties,
2000-2025: OASIS's fetal mortality rate per 1,000 live births plus fetal deaths
(key metric), the number of fetal deaths and the live births plus fetal deaths
it divides by; overall, by the mother's race and ethnicity (platform race
groups) and by the mother's age.

Bronze (this topic's ``bronze:`` field in ``topic-status.yaml``):

- ``data/bronze/health/oasis/dtt_fetaldeath``: the Fetal Deaths module's
  GetData responses, ``none``, ``race-eth`` and ``mage`` (one response each a
  year); its ``ses`` responses are read only for the SES check (decision 8);
- ``data/bronze/health/oasis/dtt_birth``: the Births module's ``none``,
  ``race-eth`` and ``mage`` responses (live births, the rest of the rate's
  denominator) and ``ses`` (the SES check).

Reading goes through public helper functions only: ``_rate_topic``
(``response_files``, ``decode_file``, ``page_rules``, ``attach_geography``,
``code_counts_by_year``) and ``_births`` (``build_one_way_year``, for the live
births and, given this module as its ``Source``, for the fetal deaths: summary
cross-checks, race and mother's-age rows, the race residual; ``county_fips_map``,
``check_bronze_years``, ``record_year``, ``finish_year``, ``export_by_year``,
``CodeTally``, ``check_page_mother_ages``). New in this file: the request and
count checks of each response, the denominator (live births plus fetal
deaths), the rate proof, the no-deliveries mask and the SES check.

Measure-family verdict (§2a; the bronze report's Measure-Family Assessment:
SINGLE TOPIC, "fetal death (20+ weeks)"): the count and the fetal mortality
rate measure the same event; the denominator is the rate's own.

Key metric (§4c): ``fetal_death_rate_per_1k`` (``rate_per_population``: a
per-N rate, the per-N in its name), OASIS's Fetal Mortality Rate, fetal deaths
per 1,000 live births plus fetal deaths (DefFetalDeath.html). It is a plain
ratio of two published counts, so ``num_fetal_deaths`` is its
``metric_component`` numerator and ``num_live_births_and_fetal_deaths`` its
denominator: OASIS's live births (its births module, the same place, year and
group) plus the fetal deaths, which reproduces every published rate (decision
4). No ``pooled_rates``: the components say how rows pool (SUM of fetal deaths
x 1,000 / SUM of the denominator). The live births alone are not a column
(denominator minus fetal deaths; the ``births`` topic serves them).

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, everything bronze holds from 2000 (pinned:
   ``EXPECTED_YEARS``); ``year`` is the calendar year of the delivery.
2. **What is counted** (pinned from the page, decision 9): a fetal death at
   20 or more weeks of gestation (the page's only count measure, ``Fetal
   Deaths >= 20 Weeks Gestation``; its welcome text: "of 20 weeks gestation or
   higher"), from fetal death certificates, of Georgia residents wherever the
   fetal death occurred, placed by the mother's county of residence.
3. **Rows.** Georgia (OASIS's own ``Georgia`` row) and its 159 counties x
   one-way breakdowns, never crossed (OASIS's requests never cross them):
   ``demographic`` (``all``, the seven platform race groups, ``race_unknown``)
   with ``mother_age = 'all'``, and ``mother_age`` (``all`` + OASIS's nine
   groups, the births page's list, pinned) with ``demographic = 'all'``. 160 x
   18 = 2,880 rows a year. The race x ethnicity ``All x All`` row and the ``All
   Mothers Reproductive`` row equal the ``none`` request (count and rate;
   checked) and are dropped; ``County Summary`` and ``Selected ... Total`` rows
   are cross-checks only. The mother's age groups add up to ``all`` (fetal
   deaths, every place and year), and counties add up to Georgia, except a
   race group's in the place-years decision 11's mask NULLs
   (data-review-claude Fix 2, 2026-10-30).
4. **The denominator and the rate proof.** ``DefFetalDeath.html``: rate =
   fetal deaths / (fetal deaths + live births) x 1,000, and "if an Age group,
   Race ... are chosen, all rates/percentages include only the choices in
   both the numerator and denominator". Live births come from the births
   module through ``_births.build_one_way_year`` (the same reading as the
   ``births`` topic: the mother's race and age). Fetal deaths x 1,000 /
   (births + fetal deaths) reproduces every published rate whose denominator
   is above 0, on the all, race and mother's-age rows (to 1e-9; the run stops
   otherwise). So both the fetal deaths and the births carry the **mother's**
   race and ethnicity (OASIS: "Mother's Race").
5. **race_unknown** (the total minus the seven race groups: unknown
   ethnicity, or non-Hispanic of unknown race) carries fetal deaths only: no
   denominator, no rate (OASIS publishes neither; a residual rate would be our
   calculation), as in ``infant_deaths``.
6. **Codes and masks.** Fetal deaths are never coded (the run stops
   otherwise). Rates: OASIS's ``-5`` (1-4 fetal deaths) only; every withheld
   rate has 1-4 fetal deaths and every row with 1-4 has a withheld rate.
   NULL with a ``null_meaning``. The one §4b mask: where a place and group had
   neither live births nor fetal deaths (denominator 0) OASIS shows a rate of 0
   (its null, zero), which is undefined; NULL, counted on the manifest per
   year. Rows with fetal deaths and no live births (a group recorded on a
   fetal death certificate that no birth certificate of the place had) keep
   OASIS's code; their rate would be 1,000 (all withheld: 1-4 fetal deaths).
7. **Series breaks, pinned and caveated, not masked.**
   - Gestational age: OASIS dates gestation by the obstetric estimate from
     2008 (applied back to 2008-2013 on 2015-12-15) instead of the last
     menstrual period, which it says lowers the rate (KDIFetalDeath.htm):
     Georgia falls from 1,292 fetal deaths (8.49) in 2007 to 1,088 (7.37) in
     2008, its largest one-year fall (8.29-9.63 a year in 2000-2007,
     7.12-8.36 since; checked).
   - Race: in 2000-2010 a far larger share of fetal deaths than of births has
     no recorded ethnicity of the mother, so the race groups' rates run low
     then; the 2007-2008 birth race recording break (multiracial deliveries)
     and the county race break of the births topics (2000-2012) apply here.
8. **SES rows stay in bronze.** OASIS's SES rates here are valid (each group
   divides by its own live births plus fetal deaths, every year; manifest
   note ``ses_rates_check``), but the demographics dimension has no SES
   category (Shane's decision). **No payer:** the page has no payer control
   and bronze holds no payer request (the page script names a payer list,
   which is never sent; checked on every request). The page has no education
   or sex control either (every request sends both empty; data-review-claude
   Fix 2).
9. **Page pins**: the measure list, the welcome text's definition (20 weeks,
   residents wherever it occurred) and the mother's age list (stop
   otherwise).
11. **Race rows where race is mostly unknown** (Shane, 2026-10-29, decision
    3 of the health gold decisions), under the orchestrator's two-event rule
    of 2026-10-30: the rate counts two recorded events with the mother's
    race on each, so the unknown share is measured on each, on
    ``mother_age = 'all'``: the place-year's fetal deaths (race_unknown /
    all) and its live births (1 - the seven groups' live births / all's, the
    county-years the births topic masks). Every race group's fetal deaths
    are NULL where the fetal deaths' share is above 20% (a place-year with no
    fetal deaths has no share, and its exact 0 counts stay); its denominator
    (live births plus fetal deaths) is NULL where either share is above 20%,
    since it contains both counts; the rate is NULL with the denominator
    (``rt.mask_unknown_race``, once per share). The row and the all,
    mother's age and race_unknown rows are kept. The pins and the county
    race break are read before the mask. Checks: the fetal deaths' half
    both ways (``rt.unknown_race_check`` and its converse); the births' half
    on the place-years whose denominators are published (data-review-claude
    Fix 1) and, since the live births' share cannot be read back from
    masked rows, its converse on the masked place-years listed in the
    contract (the YPLL topics' pattern; the births topic's 97,
    ``_births.RACE_MASK_PLACE_YEARS``, checked every run; round 2,
    2026-10-30): a race group's denominator is NULL exactly there or where
    its fetal deaths' share is over 20%; each column masked on all seven
    groups of a place-year or none, fetal deaths only with the denominator;
    the race groups' county fetal deaths and denominators bounded where the
    mask NULLs some counties (``race_group_counties_bounded_by_georgia``,
    round-2 Fix 1).
10. **Probe figures**: Georgia 2024 (906 fetal deaths, 127,210 live births
    plus fetal deaths, 7.12) and 2025 (919, 126,062, 7.29), Fulton 2024 (77,
    11,214, 6.87) and 2025 (80, 11,012, 7.26), and the figures the prose
    quotes (``PINS``, ``BREAK_PINS``, rates at 0.01).

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read. Each response goes through the shared decoder (``_dtt.decode``,
via ``rt.decode_file``), which raises unless the value count is exactly rows x
measures, so there is no partial read; rows per response are on the manifest
(``files_processed``), and every decoded row not carried to gold is recorded
as filtered with its reason. The births rows read are a note (``derived_rows``).

Dedup tie-break: a documented no-op. Each (year, place, group, mother's age)
is built once; ``sort_col`` = ``num_fetal_deaths`` would keep the published
count if a key ever repeated, and the collision guard runs first.

Quality checks authored (§15b): the rate is fetal deaths x 1,000 / the
denominator; fetal deaths never exceed the denominator; rates withheld
exactly on 1-4 fetal deaths; a published rate on every other row with a
denominator; 0 fetal deaths -> rate 0 where published; no rate where the
denominator is 0; the denominator NULL on race_unknown and on the race mask's
rows; race_unknown has no rate; the race mask's two halves (fetal deaths NULL
exactly where their share is over 20%; published denominators only where the
live births' share is at most 20%, and NULL exactly there or on the listed
place-years the live births' share masked; each column masked on all seven
groups or none); race groups add up to all and mother's ages add up to all
(fetal deaths; mother's ages also the denominator); the race groups'
denominators never exceed all's; counties add up to Georgia (a race group's
county sums bounded where the race mask NULLs some); one-way rows; the full
grid every year; tract_geoid NULL; year >= 2000.

Usage:
    uv run python -m src.etl.health.oasis.fetal_deaths.transform
"""

from __future__ import annotations

import gc
import json
import logging
from dataclasses import dataclass, field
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

TOPIC = "fetal_deaths"
MODULE = "fetaldeath"
BRONZE_DIR = rt.OASIS_ROOT / "dtt_fetaldeath"
GOLD_DIR = Path("data/gold/health/fetal_deaths")
GEO, CODE = rt.GEO, rt.CODE

# Every year bronze holds from 2000 on; a new year stops the run until the
# dated prose (2025 is the newest year) is updated.
EXPECTED_YEARS = tuple(range(2000, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"

FD = "num_fetal_deaths"
RATE = "fetal_death_rate_per_1k"
DEN = "num_live_births_and_fetal_deaths"
BIRTHS = bh.BIRTHS_COL  # live births while reading; not a gold column
AGE = bh.MOTHER_AGE_COL
PER = 1_000  # per 1,000 live births plus fetal deaths (the factor RATE spells)

FD_MEASURE = "Fetal Deaths >= 20 Weeks Gestation"
RATE_MEASURE = "Fetal Mortality Rate"
MEASURES = {FD_MEASURE: FD, RATE_MEASURE: RATE}
BIRTH_MEASURES = {bh.BIRTHS_MEASURE: BIRTHS}
SES = "SES Vulnerability"
SES_ALL = bh.LIST_TOTALS[SES][0]

SOURCE_URL = "https://oasis.state.ga.us/dtt/fetaldeath"
DEFINITIONS_URL = "https://oasis.state.ga.us/dtt/content/DefFetalDeath.html"
KNOWN_ISSUES_URL = "https://oasis.state.ga.us/dtt/content/KDIFetalDeath.htm"
# The page's own definition (its welcome text, saved with the page script).
PAGE_DEFINITION = (
    "Fetal Deaths as reported here are of 20 weeks gestation or higher.",
    "represent Georgia residents whether the fetal death occurred in Georgia or "
    "elsewhere",
)


# The fetal death module, read one-way by ``_births`` (and what
# ``check_bronze_years`` reads: directory, module, first year).
SPEC = bh.Source(bronze_dir=BRONZE_DIR, module=MODULE)

# =============================================================================
# 2. Gold schema
# =============================================================================

NATURAL_KEYS = ["year", "county_fips", "tract_geoid", "demographic", AGE]
METRIC_COLUMNS = [RATE, FD, DEN]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "demographic": pl.Utf8,
    AGE: pl.Utf8,
    RATE: pl.Float64,
    FD: pl.Int64,
    DEN: pl.Int64,
    "detail_level": pl.Utf8,
}
# Dedup tie-break: a no-op by construction (each key is built once); were a
# key ever repeated, the row with the larger published count would win.
LAYOUT = bh.Layout(
    natural_keys=tuple(NATURAL_KEYS),
    metric_columns=tuple(METRIC_COLUMNS),
    target_types=TARGET_TYPES,
    sort_col=FD,
)
STANDARD_COLUMNS = LAYOUT.standard_columns
NUM_PLACES = 160  # Georgia + 159 counties
ROWS_PER_YEAR = NUM_PLACES * (len(bh.DEMOGRAPHICS) + len(bh.AGE_GROUPS))

# =============================================================================
# 3. Pins (checked every run; the prose quotes them)
# =============================================================================


def _pin(
    year: int,
    demographic: str = "all",
    mother_age: str = "all",
    county: str | None = None,
    **values,
) -> dict:
    keys = {"county_fips": county, "year": year, "demographic": demographic}
    return keys | {AGE: mother_age} | values


FULTON = "13121"
GA_2024 = {FD: 906, DEN: 127_210, RATE: 7.12}
GA_2025 = {FD: 919, DEN: 126_062, RATE: 7.29}
FULTON_2024 = {FD: 77, DEN: 11_214, RATE: 6.87}
PINS: list[dict] = [
    _pin(2024, **GA_2024),
    _pin(2025, **GA_2025),
    _pin(2024, county=FULTON, **FULTON_2024),
    _pin(2025, county=FULTON, **{FD: 80, DEN: 11_012, RATE: 7.26}),
    _pin(2024, "black", **{FD: 431, DEN: 39_306, RATE: 10.97}),
    _pin(2024, "white", **{FD: 266, DEN: 53_365, RATE: 4.98}),
    _pin(2024, "hispanic", **{FD: 144, DEN: 24_221, RATE: 5.95}),
    _pin(2024, "race_unknown", **{FD: 15, DEN: None, RATE: None}),
    _pin(2024, mother_age="15_17", **{FD: 15, DEN: 1_573, RATE: 9.54}),
]
# The gestational-age break (decision 7; KDIFetalDeath.htm).
GA_2007 = {FD: 1_292, DEN: 152_096, RATE: 8.49}
GA_2008 = {FD: 1_088, DEN: 147_552, RATE: 7.37}
BREAK_YEAR = 2008  # the obstetric estimate from here
BREAK_PINS: list[dict] = [_pin(2007, **GA_2007), _pin(2008, **GA_2008)]
# The births race recording break (_births.RACE_BREAK_BIRTHS) as it reaches
# this denominator: multiracial live births plus fetal deaths.
MULTIRACIAL_DEN = {2006: 654, 2007: 3_542, 2008: 6_970}
BREAK_PINS += [
    _pin(year, "multiracial", **{DEN: n}) for year, n in MULTIRACIAL_DEN.items()
]
# Counties run the other way (data-review-claude Fix 1): in the county-years
# whose deliveries mostly lack the mother's race, the live births lack it more
# often than the fetal deaths, so race-group rates run high.
BEN_HILL = "13017"
COUNTY_BREAK_PINS: list[dict] = [
    _pin(2009, "black", county=BEN_HILL, **{FD: 5, DEN: 58, RATE: 86.21}),
    _pin(2009, county=BEN_HILL, **{FD: 5, DEN: 301, RATE: 16.61}),
]
# Race: the share of Georgia's fetal deaths with no recorded race or
# ethnicity of the mother (race_unknown) is above STABLE_FROM's highest in
# every year before it (checked in facts).
STABLE_FROM = 2011


def assert_pins(gold: pl.DataFrame, pins: list[dict]) -> None:
    """Stop unless each pinned row has its documented values (rates at 0.01,
    counts exactly)."""
    for pin in pins:
        cond = pl.lit(True)
        for k in ("year", "demographic", AGE):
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
# 4. Page, requests and counts
# =============================================================================


def _add(checks: dict[str, int], name: str, n: int) -> None:
    checks[name] = checks.get(name, 0) + n


def check_page() -> dict:
    """Decision 9: the measures, the definition and the mother's age list are
    the pinned ones; no payer request exists. Returns what was checked."""
    path = BRONZE_DIR / "config" / "data" / "measureFetalDeath.json"
    measures = [m["value"] for m in json.loads(path.read_text())]
    if measures != list(MEASURES):
        raise ValueError(f"{path.name}: the page lists {measures}; update MEASURES")
    js = (BRONZE_DIR / "config" / "js" / f"wq.page.{MODULE}.js").read_text(
        encoding="utf-8-sig"
    )
    missing = [s for s in PAGE_DEFINITION if s not in js]
    if missing:
        raise ValueError(f"the page's definition changed: {missing} not found")
    payer = sorted(p.name for p in BRONZE_DIR.glob("*/*_payer.json.gz"))
    if payer:
        raise ValueError(f"payer responses in bronze {payer[:3]}: revisit decision 8")
    return {
        "measures": measures,
        "definition": list(PAGE_DEFINITION),
        "mother_age_list": bh.check_page_mother_ages(BRONZE_DIR),
    }


def check_request(request: dict, where: str) -> None:
    """Every request asks both measures and selects no payer, sex or education."""
    if request.get("Measure") != list(MEASURES):
        raise ValueError(f"{where}: measures {request.get('Measure')}")
    for key in ("Payor", "Sex", "Education"):
        if request.get(key):
            raise ValueError(f"{where}: a {key} selection {request[key]}")


def check_counts(frame: pl.DataFrame, where: str) -> None:
    """Decision 6: every fetal death count published, whole and >= 0."""
    coded = frame.filter(pl.col(FD + CODE).is_not_null()).height
    nulls = frame[FD].null_count()
    bad = frame.filter((pl.col(FD) != pl.col(FD).round(0)) | (pl.col(FD) < 0)).height
    if coded or nulls or bad:
        raise ValueError(
            f"{where}: {coded} coded, {nulls} NULL, {bad} fractional or negative "
            "fetal deaths: the prose says OASIS publishes every count."
        )


def check_birth_counts(frame: pl.DataFrame, where: str) -> None:
    """Live births are never coded, NULL or fractional (the births topic's
    finding, kept enforced: the denominator relies on it)."""
    coded = frame.filter(pl.col(BIRTHS + CODE).is_not_null()).height
    bad = frame.filter(
        pl.col(BIRTHS).is_null() | (pl.col(BIRTHS) != pl.col(BIRTHS).round(0))
    ).height
    if coded or bad:
        raise ValueError(f"{where}: {coded} coded, {bad} NULL or fractional births")


# =============================================================================
# 5. One year: fetal deaths, live births, the rate
# =============================================================================


@dataclass
class YearStats:
    """What a year's rate handling found, recorded on the manifest."""

    births_rows_read: int = 0
    unknown_race_fetal_deaths: int = 0  # Georgia, OASIS's Unknown race
    rates_reproduced: int = 0
    no_deliveries_masked: int = 0
    no_births_with_fetal_deaths: int = 0
    births_files: list[tuple[str, int]] = field(default_factory=list)


def check_response(frame: pl.DataFrame, request: dict, where: str) -> None:
    """Each fetal death response: the request (decision 9) and the counts
    (decision 6), before ``_births``' summary and race checks."""
    check_request(request, where)
    check_counts(frame, where)


def build_fd_year(
    year: int, rules, manifest: TransformManifest, checks: dict[str, int]
) -> tuple[pl.DataFrame, bh.BirthYearCounts, int]:
    """Decision 3: one year's fetal death rows, one-way (``none``, the race
    groups with ``mother_age = 'all'``, the mother's ages with ``demographic =
    'all'``) plus ``race_unknown`` (fetal deaths only, decision 5; its rate
    stays NULL): ``_births.build_one_way_year`` on this module. Columns:
    ``Geography``, ``demographic``, ``mother_age``, fetal deaths and rate with
    their codes; also returns Georgia's fetal deaths of unknown race (every
    ethnicity), for a note."""
    frame, counts = bh.build_one_way_year(
        year,
        MEASURES,
        [FD],
        manifest,
        checks,
        rules,
        source=SPEC,
        check_response=check_response,
    )
    return frame, counts, counts.unknown_race_births


def check_rates(frame: pl.DataFrame, where: str) -> int:
    """Decision 4: stop unless fetal deaths x 1,000 / the denominator is every
    published rate whose denominator is above 0. Returns the rates reproduced."""
    rows = frame.filter(pl.col(RATE).is_not_null() & (pl.col(DEN) > 0))
    calc = pl.col(FD) * PER / pl.col(DEN)
    bad = rows.filter(
        (calc - pl.col(RATE)).abs() > 1e-9 * pl.max_horizontal(1.0, pl.col(RATE))
    )
    if bad.height:
        raise ValueError(
            f"{where}: the rate is not fetal deaths x 1,000 / (live births + "
            f"fetal deaths) on {bad.height} rows: {bad.head(5)}"
        )
    return rows.height


NO_DELIVERIES_REASON = (
    "no live births and no fetal deaths in the place and group (denominator "
    "0): OASIS shows a rate of 0 (its null, zero), but a rate per 1,000 live "
    "births plus fetal deaths with none is undefined; NULL, counts kept (0)"
)


def mask_no_deliveries(
    frame: pl.DataFrame, where: str
) -> tuple[pl.DataFrame, int, int]:
    """Decision 6's mask: NULL the rate wherever the denominator is 0.

    Stops on a row with a denominator of 0 and a published rate other than 0
    (not OASIS's zero display). Returns the frame, the rates NULLed and the
    rows with fetal deaths and no live births (counted, never masked: OASIS
    withholds or publishes their rate itself)."""
    empty = pl.col(DEN) == 0
    unexpected = frame.filter(empty & pl.col(RATE).is_not_null() & (pl.col(RATE) != 0))
    if unexpected.height:
        raise ValueError(
            f"{where}: {unexpected.height} rows with no deliveries carry a rate "
            f"other than 0: {unexpected.head(5)}"
        )
    masked = int(frame.select((empty & pl.col(RATE).is_not_null()).sum()).item())
    births_zero = int(
        frame.select(
            (
                (pl.col(BIRTHS) == 0)
                & (pl.col(FD) > 0)
                & (pl.col("demographic") != rt.RACE_UNKNOWN)
            ).sum()
        ).item()
    )
    frame = frame.with_columns(
        pl.when(empty).then(None).otherwise(pl.col(RATE)).alias(RATE)
    )
    return frame, masked, births_zero


def build_year(
    year: int,
    rules,
    brules,
    manifest: TransformManifest,
    checks: dict[str, int],
    bchecks: dict[str, int],
) -> tuple[pl.DataFrame, bh.BirthYearCounts, YearStats]:
    """One year's rows at the gold grain (``Geography`` still a name), with
    the denominator, the rate proved and the mask applied."""
    where = f"{MODULE} {year}"
    frame, counts, unknown_race = build_fd_year(year, rules, manifest, checks)
    births, bcounts = bh.build_one_way_year(
        year, BIRTH_MEASURES, [BIRTHS], manifest, bchecks, brules
    )
    check_birth_counts(births.filter(pl.col("demographic") != rt.RACE_UNKNOWN), where)
    stats = YearStats(
        births_rows_read=bcounts.bronze_rows,
        unknown_race_fetal_deaths=unknown_race,
        births_files=[(name, rows) for name, _, rows in bcounts.files],
    )
    keys = [GEO, "demographic", AGE]
    frame = frame.join(births.select(*keys, BIRTHS), on=keys, how="left")
    missing = frame.filter(
        pl.col(BIRTHS).is_null() & (pl.col("demographic") != rt.RACE_UNKNOWN)
    )
    if missing.height or frame.height != births.height:
        raise ValueError(f"{where}: rows without live births: {missing.head(5)}")
    # Decision 5: race_unknown has no denominator (and so no rate).
    frame = frame.with_columns(
        pl.when(pl.col("demographic") == rt.RACE_UNKNOWN)
        .then(None)
        .otherwise(pl.col(BIRTHS) + pl.col(FD))
        .alias(DEN)
    )
    stats.rates_reproduced = check_rates(frame, where)
    frame, stats.no_deliveries_masked, stats.no_births_with_fetal_deaths = (
        mask_no_deliveries(frame, where)
    )
    return frame, counts, stats


def check_ses(year: int, rules, brules, out: dict) -> None:
    """Decision 8: whether OASIS's SES rates divide by the SES group's own
    live births plus fetal deaths or by the whole place's. Every published
    rate with fetal deaths is compared with both (rows not carried to gold)."""
    (path,) = rt.response_files(BRONZE_DIR, MODULE, year, "ses", None)
    fd = rt.decode_file(path, rules, MEASURES, year=year)[0]
    (bpath,) = rt.response_files(bh.BIRTH_DIR, bh.MODULE, year, "ses", None)
    births = rt.decode_file(bpath, brules, BIRTH_MEASURES, year=year)[0]
    joined = fd.filter(~pl.col("is_summary")).join(
        births.filter(~pl.col("is_summary")).select(GEO, SES, BIRTHS),
        on=[GEO, SES],
        how="left",
    )
    total = joined.filter(pl.col(SES) == SES_ALL).select(
        GEO, (pl.col(BIRTHS) + pl.col(FD)).alias("place_den")
    )
    rows = (
        joined.filter(
            (pl.col(SES) != SES_ALL) & pl.col(RATE).is_not_null() & (pl.col(FD) > 0)
        )
        .join(total, on=GEO, how="left")
        .with_columns((pl.col(BIRTHS) + pl.col(FD)).alias("group_den"))
    )

    def _matches(den: str) -> int:
        calc = pl.col(FD) * PER / pl.col(den)
        return rows.filter(
            (calc - pl.col(RATE)).abs() <= 1e-9 * pl.max_horizontal(1.0, pl.col(RATE))
        ).height

    own = _matches("group_den")
    if own != rows.height:
        raise ValueError(
            f"{year}: {rows.height - own} SES rates do not divide by the group's "
            "own live births plus fetal deaths; update decision 8 and the prose"
        )
    out[str(year)] = {
        "files": [f"{year}/{path.name}", f"{year}/{bpath.name}"],
        "rates_with_fetal_deaths": rows.height,
        "equal_fetal_deaths_over_group_deliveries": own,
        "equal_fetal_deaths_over_place_deliveries": _matches("place_den"),
    }


# =============================================================================
# 6. Finishing a year, the whole run
# =============================================================================


def record_year(
    manifest: TransformManifest,
    year: int,
    counts: bh.BirthYearCounts,
    stats: YearStats,
    skipped: int,
) -> None:
    """Row accounting (decoded rows in, every row not carried named) and the
    year's rate handling."""
    bh.record_year(manifest, year, counts, list(MEASURES), skipped)
    manifest.record_masked(
        RATE, stats.no_deliveries_masked, NO_DELIVERIES_REASON, years=[year]
    )
    notes = manifest.notes
    notes.setdefault("births_rows_read", {})[str(year)] = {
        "rows": stats.births_rows_read,
        "files": [f"dtt_birth/{name}" for name, _ in stats.births_files],
    }
    notes.setdefault("rates_reproduced_from_births", {})[str(year)] = (
        stats.rates_reproduced
    )
    notes.setdefault("georgia_fetal_deaths_of_unknown_race", {})[str(year)] = (
        stats.unknown_race_fetal_deaths
    )
    if stats.no_births_with_fetal_deaths:
        notes.setdefault("no_births_rows_with_fetal_deaths", {})[str(year)] = (
            stats.no_births_with_fetal_deaths
        )


def finish_year(frame: pl.DataFrame, tally: bh.CodeTally) -> pl.DataFrame:
    """Codes tallied and dropped, counts cast, then gold (harmonize, collision
    guard, dedup, geography nulling: ``_births.finish_year``)."""
    tally.add(frame)
    frame = frame.drop(FD + CODE, RATE + CODE, BIRTHS).with_columns(
        pl.col(FD).cast(pl.Int64), pl.col(DEN).cast(pl.Int64)
    )
    return bh.finish_year(frame, LAYOUT)


def build_gold(manifest: TransformManifest, years: tuple[int, ...]):
    """Every year read, checked and finished before the next. Returns gold
    and the rate codes (``{column: {code: rows}}``)."""
    manifest.add_note("page_checks", check_page())
    rules = rt.page_rules(BRONZE_DIR, MODULE)
    brules = rt.page_rules(bh.BIRTH_DIR, bh.MODULE)
    fips = bh.county_fips_map(SPEC)
    checks: dict[str, int] = {}
    bchecks: dict[str, int] = {}
    ses: dict[str, dict] = {}
    tally = bh.CodeTally([RATE])
    parts = []
    for year in years:
        frame, counts, stats = build_year(
            year, rules, brules, manifest, checks, bchecks
        )
        frame, skipped = rt.attach_geography(frame, fips)
        frame = frame.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        record_year(manifest, year, counts, stats, skipped)
        check_ses(year, rules, brules, ses)
        part = finish_year(frame, tally)
        logger.info(
            f"{year}: {part.height:,} rows ({counts.bronze_rows:,} decoded fetal "
            f"death rows, {stats.births_rows_read:,} births rows)"
        )
        parts.append(part)
        del frame
        gc.collect()
    manifest.add_note("summary_row_checks", checks)
    manifest.add_note("births_summary_row_checks", bchecks)
    manifest.add_note("ses_rates_check", ses)
    manifest.add_note(
        "not_read",
        "The SES responses (fetal deaths and births) are read only for "
        "ses_rates_check; their rows stay in bronze. No payer request exists "
        "(the page has no payer control). The page has no education or sex "
        "control either (every request sends both empty).",
    )
    codes = tally.record(manifest)
    return pl.concat(parts, how="vertical"), codes[RATE]


# =============================================================================
# 6b. Race rows where race is mostly unknown (Shane, 2026-10-29, decision 11)
# =============================================================================

RACE_MASK_COLUMNS = (FD, DEN, RATE)
# The two-event rule (orchestrator, 2026-10-30): fetal deaths by their own
# share; the denominator (live births + fetal deaths) and the rate by either.
FD_MASK_COLUMNS = (FD, DEN, RATE)
BIRTHS_MASK_COLUMNS = (DEN, RATE)
FD_MASK_REASON = (
    "the mother's race or ethnicity unknown for more than 20% of the "
    "place-year's fetal deaths (race_unknown / all, mother_age 'all'): each "
    "known race group's fetal deaths, denominator (which contains them) and "
    "rate are NULL, row kept (our mask)"
)
BIRTHS_MASK_REASON = (
    "the mother's race or ethnicity unknown for more than 20% of the "
    "place-year's live births (1 - the seven groups' live births / all's, "
    "mother_age 'all'; the county-years the births topic masks): each known "
    "race group's denominator and rate are NULL, its fetal deaths and row "
    "kept (our mask)"
)


def race_unknown_shares(gold: pl.DataFrame) -> pl.DataFrame:
    """Each place-year's unknown shares of its two events (``mother_age =
    'all'`` rows): fetal deaths (race_unknown / all) and live births (1 - the
    seven groups' live births / all's; live births = denominator - fetal
    deaths), and ``unknown_share``, the larger (``rt.mask_unknown_race``'s
    shape). A share on no events is NULL (never masked)."""
    rows = gold.filter(pl.col(AGE) == "all")
    births = pl.col(DEN) - pl.col(FD)
    wide = rows.group_by("year", "county_fips").agg(
        fd_all=pl.col(FD).filter(pl.col("demographic") == "all").first(),
        fd_unknown=pl.col(FD).filter(pl.col("demographic") == rt.RACE_UNKNOWN).first(),
        b_all=births.filter(pl.col("demographic") == "all").first(),
        b_groups=births.filter(pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS)).sum(),
    )
    out = wide.select(
        "year",
        "county_fips",
        pl.when(pl.col("fd_all") > 0)
        .then(pl.col("fd_unknown") / pl.col("fd_all"))
        .alias("fd_share"),
        pl.when(pl.col("b_all") > 0)
        .then(1 - pl.col("b_groups") / pl.col("b_all"))
        .alias("births_share"),
    )
    return out.with_columns(unknown_share=pl.max_horizontal("fd_share", "births_share"))


def mask_race(
    gold: pl.DataFrame, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict]:
    """Decision 11 (the two-event rule): NULL every known race group's fetal
    deaths, denominator and rate of each place-year whose fetal deaths are
    more than 20% of unknown race, and its denominator and rate where its
    live births are (``rt.mask_unknown_race`` once per share; the all,
    mother's age and race_unknown rows untouched). Recorded on the manifest
    (one event per column and share, the place-years per year); returns gold
    and the facts."""
    shares = race_unknown_shares(gold)
    overs = []
    cells: dict[str, int] = {}
    for share, columns, reason in (
        ("fd_share", FD_MASK_COLUMNS, FD_MASK_REASON),
        ("births_share", BIRTHS_MASK_COLUMNS, BIRTHS_MASK_REASON),
    ):
        gold, over, half = rt.mask_unknown_race(
            gold,
            shares.select("year", "county_fips", pl.col(share).alias("unknown_share")),
            columns=columns,
        )
        overs.append(over.select("year", "county_fips"))
        for col, per_year in half.items():
            if per_year:
                manifest.record_masked(
                    col, sum(per_year.values()), reason, years=sorted(per_year)
                )
            cells[col] = cells.get(col, 0) + sum(per_year.values())
    over = pl.concat(overs).unique()
    by_year = dict(over.group_by("year").len().sort("year").iter_rows())
    manifest.notes[rt.UNKNOWN_RACE_NOTE] = {str(y): n for y, n in by_year.items()}
    hit = shares.join(over, on=["year", "county_fips"], how="semi", nulls_equal=True)
    limit = rt.UNKNOWN_RACE_SHARE_MAX
    by_fd = (pl.col("fd_share") > limit).fill_null(False)
    by_births = (pl.col("births_share") > limit).fill_null(False)
    # The live births' place-years, listed in the contract for their converse
    # check (the share can't be read back from masked rows), and the births
    # topic's own count (round 2, 2026-10-30).
    births_place_years = [
        [int(y), c]
        for y, c in hit.filter(by_births)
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
        "by_fetal_deaths": hit.filter(by_fd).height,
        "by_births": hit.filter(by_births).height,
        "by_both": hit.filter(by_fd & by_births).height,
        "by_births_only": hit.filter(~by_fd).height,
        "births_only_zero_fetal_deaths": hit.filter(
            ~by_fd & pl.col("fd_share").is_null()
        ).height,
        "georgia_years": sorted(
            over.filter(pl.col("county_fips").is_null())["year"].to_list()
        ),
        "first_year": min(by_year) if by_year else None,
        "last_year": max(by_year) if by_year else None,
        "since_2013": sum(n for y, n in by_year.items() if y >= 2013),
        "counties": over["county_fips"].drop_nulls().n_unique(),
        "cells": cells,
        "births_place_years": births_place_years,
    }
    manifest.add_note("race_mask", facts)
    return gold, facts


# =============================================================================
# 7. Facts the prose quotes (checked every run)
# =============================================================================

UNKNOWN_SHARE_FLAG = 0.25  # county-years: share of the denominator without race


def _county_race_break_facts(totals: pl.DataFrame) -> dict:
    """County-years whose live births plus fetal deaths are more than
    :data:`UNKNOWN_SHARE_FLAG` without the mother's race or ethnicity (all
    minus the seven race groups; ``totals``: ``mother_age = 'all'`` rows).
    Stops unless none is from :data:`bh.RACE_COUNTY_SETTLED_FROM` on and the
    counties with the most are the births topics' :data:`bh.BORDER_COUNTIES`."""
    wide = (
        totals.filter(
            pl.col("county_fips").is_not_null()
            & pl.col("demographic").is_in(["all", *rt.KNOWN_RACE_GROUPS])
        )
        .group_by("year", "county_fips")
        .agg(
            total=pl.col(DEN).filter(pl.col("demographic") == "all").first(),
            groups=pl.col(DEN).filter(pl.col("demographic") != "all").sum(),
        )
        .filter(pl.col("total") > 0)
        .with_columns(share=1 - pl.col("groups") / pl.col("total"))
    )
    flagged = wide.filter(pl.col("share") > UNKNOWN_SHARE_FLAG)
    late = flagged.filter(pl.col("year") >= bh.RACE_COUNTY_SETTLED_FROM)
    most = (
        flagged.group_by("county_fips")
        .len()
        .sort(["len", "county_fips"], descending=[True, False])
        .head(len(bh.BORDER_COUNTIES))
    )
    if late.height or set(most["county_fips"]) != set(bh.BORDER_COUNTIES):
        raise ValueError(
            f"county race break moved: {late.height} county-years above "
            f"{UNKNOWN_SHARE_FLAG:.0%} from {bh.RACE_COUNTY_SETTLED_FROM}; most "
            f"years: {most.to_dicts()}; update the prose."
        )
    # The direction (data-review-claude Fix 1): in those county-years every
    # published nonzero race-group rate is above the county's all-group rate.
    keys = ["year", "county_fips"]
    rates = totals.filter(pl.col("county_fips").is_not_null()).join(
        flagged.select(keys), on=keys, how="semi"
    )
    groups = rates.filter(
        pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS) & (pl.col(RATE) > 0)
    ).join(
        rates.filter(pl.col("demographic") == "all").select(
            *keys, pl.col(RATE).alias("all_rate")
        ),
        on=keys,
        how="left",
    )
    below = groups.filter(~(pl.col(RATE) > pl.col("all_rate")))
    if below.height or not groups.height:
        raise ValueError(
            f"county race break: {below.height} of {groups.height} race-group "
            "rates in flagged county-years are not above all's; update the prose"
        )
    return {
        "county_flagged_group_rates": groups.height,
        # The prose says those county-years' race-group rates are NULL here:
        # masked_facts checks it on the served gold.
        "county_unknown_flagged_keys": sorted(
            [y, f] for y, f in flagged.select("year", "county_fips").iter_rows()
        ),
        "county_unknown_flagged": flagged.height,
        "county_unknown_counties": flagged["county_fips"].n_unique(),
        "county_unknown_first_year": int(flagged["year"].min()),
        "county_unknown_last_year": int(flagged["year"].max()),
        "county_unknown_share_max": round(float(flagged["share"].max()), 3),
        "county_unknown_share_max_settled": round(
            float(
                wide.filter(pl.col("year") >= bh.RACE_COUNTY_SETTLED_FROM)[
                    "share"
                ].max()
            ),
            3,
        ),
    }


def _race_unknown_facts(state: pl.DataFrame) -> dict:
    """Georgia's race_unknown share of fetal deaths (and of the denominator,
    all minus the race groups), by year. Stops unless every year before
    :data:`STABLE_FROM` is above every year from it (the prose's split)."""
    wide = (
        state.group_by("year")
        .agg(
            fd_all=pl.col(FD).filter(pl.col("demographic") == "all").first(),
            fd_unknown=pl.col(FD)
            .filter(pl.col("demographic") == rt.RACE_UNKNOWN)
            .first(),
            den_all=pl.col(DEN).filter(pl.col("demographic") == "all").first(),
            den_groups=pl.col(DEN)
            .filter(pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS))
            .sum(),
        )
        .with_columns(
            fd_share=pl.col("fd_unknown") / pl.col("fd_all"),
            den_share=1 - pl.col("den_groups") / pl.col("den_all"),
        )
        .sort("year")
    )
    early = wide.filter(pl.col("year") < STABLE_FROM)
    late = wide.filter(pl.col("year") >= STABLE_FROM)
    if early["fd_share"].min() <= late["fd_share"].max():
        raise ValueError(
            f"race_unknown share of fetal deaths: {early['fd_share'].min():.3f} "
            f"before {STABLE_FROM}, up to {late['fd_share'].max():.3f} since; "
            "update STABLE_FROM and the prose"
        )
    return {
        "fd_unknown_share_early": [
            round(float(early["fd_share"].min()), 3),
            round(float(early["fd_share"].max()), 3),
        ],
        "fd_unknown_share_late_max": round(float(late["fd_share"].max()), 3),
        "den_unknown_share_early_max": round(float(early["den_share"].max()), 3),
        "fd_unknown_share_by_year": {
            str(y): round(float(s), 4)
            for y, s in wide.select("year", "fd_share").iter_rows()
        },
    }


def facts(gold: pl.DataFrame, manifest: TransformManifest) -> dict:
    """Data-derived figures of OASIS's published values (before our race
    mask: the pins, the breaks, the county race break), checked."""
    assert_pins(gold, PINS + BREAK_PINS + COUNTY_BREAK_PINS)
    totals = gold.filter(pl.col(AGE) == "all")
    state = totals.filter(pl.col("county_fips").is_null())
    ga = state.filter(pl.col("demographic") == "all")
    before = ga.filter(pl.col("year") < BREAK_YEAR)[RATE]
    after = ga.filter(pl.col("year") >= BREAK_YEAR)[RATE]
    # The break year's fall is Georgia's largest one-year fall (the prose
    # quotes it, and the two ranges, as the gestational-age change).
    falls = ga.sort("year").select("year", pl.col(RATE).diff().alias("d"))
    largest = falls.sort("d", nulls_last=True).row(0, named=True)
    if largest["year"] != BREAK_YEAR or before.mean() <= after.mean():
        raise ValueError(
            f"Georgia's largest one-year fall is {largest}, not {BREAK_YEAR}, or "
            "the rate is not lower after it; update the break prose"
        )
    county = gold.filter(
        pl.col("county_fips").is_not_null() & pl.col(RATE).is_not_null()
    )
    top = (
        county.filter((pl.col("demographic") == "all") & (pl.col(AGE) == "all"))
        .sort([RATE, "year"], descending=[True, False])
        .row(0, named=True)
    )
    masked = sum(
        int(e["count"])
        for e in manifest.masked_values
        if e["column"] == RATE and e["reason"] == NO_DELIVERIES_REASON
    )
    no_den = gold.filter(pl.col(DEN) == 0)
    if no_den.filter(pl.col(RATE).is_not_null()).height or masked != no_den.height:
        raise ValueError(
            f"no-deliveries mask: manifest {masked}, gold {no_den.height} rows "
            "with a denominator of 0"
        )
    out = {
        "no_deliveries_masked": masked,
        "georgia_2024": GA_2024,
        "georgia_2025": GA_2025,
        "fulton_2024": FULTON_2024,
        "georgia_2007": GA_2007,
        "georgia_2008": GA_2008,
        "georgia_rate_before_break": [
            round(float(before.min()), 2),
            round(float(before.max()), 2),
        ],
        "georgia_rate_since_break": [
            round(float(after.min()), 2),
            round(float(after.max()), 2),
        ],
        **_race_unknown_facts(state),
        **_county_race_break_facts(totals),
        "highest_county_rate": {
            k: top[k] for k in ("year", "county_fips", RATE, FD, DEN)
        },
    }
    return out


def masked_facts(
    gold: pl.DataFrame, manifest: TransformManifest, pre: dict, race_mask: dict
) -> dict:
    """The served (masked) gold's figures: the highest county rate of any
    row, the rows without a rate, the no-deliveries mask; the whole set on
    the manifest."""
    county = gold.filter(
        pl.col("county_fips").is_not_null() & pl.col(RATE).is_not_null()
    )
    # The highest county rate of any row, totals preferred among ties.
    top_any = (
        county.with_columns(
            _detail=(pl.col("demographic") != "all").cast(pl.Int8)
            + (pl.col(AGE) != "all").cast(pl.Int8)
        )
        .sort([RATE, "_detail", "year"], descending=[True, False, False])
        .row(0, named=True)
    )
    flagged = pl.DataFrame(
        pre["county_unknown_flagged_keys"],
        schema={"year": pl.Int32, "county_fips": pl.Utf8},
        orient="row",
    )
    published = gold.filter(
        pl.col("demographic").is_in(rt.KNOWN_RACE_GROUPS)
        & (pl.col(AGE) == "all")
        & pl.col(RATE).is_not_null()
    ).join(flagged, on=["year", "county_fips"], how="semi")
    if published.height:
        raise ValueError(
            "the county race break's county-years keep race-group rates (the "
            f"prose says they are NULL): {published.head(5)}"
        )
    with_fd = gold.filter((pl.col(FD) > 0) & (pl.col("demographic") != rt.RACE_UNKNOWN))
    out = {
        **pre,
        "race_mask": race_mask,
        "highest_county_rate_any_row": {
            k: top_any[k]
            for k in ("year", "county_fips", "demographic", AGE, RATE, FD, DEN)
        },
        "rows_with_fetal_deaths": with_fd.height,
        "rows_with_fetal_deaths_without_rate": with_fd[RATE].null_count(),
    }
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 8. Contract prose
# =============================================================================

TITLE = "Fetal Deaths and Fetal Mortality Rates"
SUMMARY = (
    "Fetal deaths (stillbirths at 20+ weeks of gestation) and fetal mortality "
    "rates per 1,000 live births plus fetal deaths by the mother's race, "
    f"ethnicity and age, Georgia and its counties, {YEARS_TEXT} (DPH OASIS)."
)


def description_text() -> str:
    return (
        "Fetal deaths (stillbirths: deaths of a fetus at 20 or more weeks of "
        "gestation, before delivery) to mothers who live in Georgia, by the "
        f"mother's county of residence, Georgia and its 159 counties, {YEARS_TEXT}, "
        "from Georgia DPH OASIS (fetal death certificates): the fetal mortality "
        "rate per 1,000 live births plus fetal deaths (key metric), the number "
        "of fetal deaths, and the live births plus fetal deaths it divides by. "
        "Overall, by the mother's race and ethnicity, and by the mother's age "
        "(never crossed). Infant deaths after a live birth are a separate topic "
        "(infant_deaths)."
    )


def _county_pin(demographic: str) -> dict:
    (pin,) = (p for p in COUNTY_BREAK_PINS if p["demographic"] == demographic)
    return pin


def _and(names: list[str]) -> str:
    return f"{', '.join(names[:-1])} and {names[-1]}"


def _place(row: dict) -> str:
    return (
        f"{row[RATE]:.1f} (county {row['county_fips']}, {row['year']}: "
        f"{row[FD]} fetal deaths, {row[DEN]:,} live births plus fetal deaths)"
    )


def _any_row(f: dict) -> str:
    a = f["highest_county_rate_any_row"]
    group = a["demographic"] if a[AGE] == "all" else f"mother_age {a[AGE]}"
    return (
        f"{a[RATE]:.1f} (county {a['county_fips']}, {a['year']}, {group}: "
        f"{a[FD]} fetal deaths, {a[DEN]:,} live births plus fetal deaths)"
    )


def lead_text(f: dict) -> str:
    """The sentences inside Data Talk's 500-character cut."""
    lo, hi = f["fd_unknown_share_early"]
    return (
        "Fetal deaths at 20+ weeks of gestation, by the mother's county of "
        "residence; rates are per 1,000 live births plus fetal deaths. From "
        f"{BREAK_YEAR} OASIS dates gestation by the obstetric estimate, lowering "
        f"the rate: compare across {BREAK_YEAR} with care. Race is the mother's; "
        f"in 2000-{STABLE_FROM - 1} {lo * 100:.0f}-"
        f"{hi:.0%} of fetal deaths a year lack it, so Georgia's race-group rates "
        "then run low; race-group rates are NULL where over 20% of fetal deaths "
        "or births lack it (our mask). "
        "OASIS withholds rates on 1-4 fetal deaths (NULL here). "
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    without = f["rows_with_fetal_deaths_without_rate"] / f["rows_with_fetal_deaths"]
    b_lo, b_hi = f["georgia_rate_before_break"]
    a_lo, a_hi = f["georgia_rate_since_break"]
    multi = MULTIRACIAL_DEN
    lo, hi = f["fd_unknown_share_early"]
    return (
        lead_text(f)
        # --- after Data Talk's cut ---
        + "A fetal death is OASIS's: a death before complete delivery, with no "
        "sign of life after it, reported on a fetal death certificate; OASIS "
        "counts those at 20 or more weeks of gestation, of Georgia residents "
        f"wherever the fetal death occurred. {DEN} is OASIS's live births (its "
        "births module, the "
        "same place, year and group, the mother's race and age) plus the fetal "
        f"deaths, our sum; {FD} x 1,000 / {DEN} reproduces every published "
        "rate, which OASIS defines the same way (live births = "
        f"{DEN} - {FD}). Gestational age: on 2015-12-15 OASIS moved from a "
        "gestational age based on the last menstrual period to the obstetric "
        f"estimate (the national standard) and applied it back to {BREAK_YEAR}; "
        "its known data issues say the new method lowers gestational ages "
        "slightly ('~0.5 per 1,000'), so the fetal mortality rate is lower "
        f"than in 2007 ({KNOWN_ISSUES_URL}). Georgia's fetal deaths fell from "
        f"{GA_2007[FD]:,} ({GA_2007[RATE]}) in 2007 to {GA_2008[FD]:,} "
        f"({GA_2008[RATE]}) in {BREAK_YEAR}, its largest one-year fall; its rate "
        f"was {b_lo}-{b_hi} a year in 2000-2007 and {a_lo}-{a_hi} since. "
        f"{bh.RACE_SENTENCE} {bh.ONE_WAY_SENTENCE} Both the fetal deaths and the "
        "live births carry the mother's race and ethnicity. Fetal death "
        "certificates leave the mother's ethnicity or race unrecorded far more "
        "often than birth certificates: race_unknown is "
        f"{lo * 100:.0f}-{hi:.0%} of Georgia's fetal deaths a year "
        f"in 2000-{STABLE_FROM - 1} (at most {f['fd_unknown_share_late_max']:.0%} "
        f"since) but at most {f['den_unknown_share_early_max']:.0%} of its live "
        "births plus fetal deaths, so those fetal deaths fall in no race group "
        "while their group's births stay in the denominator. The births' race "
        "recording break of 2007-2008 reaches the denominator: multiracial "
        f"live births plus fetal deaths were {multi[2006]:,} in 2006, "
        f"{multi[2007]:,} in 2007 and {multi[2008]:,} in 2008 (see the births "
        "topic). Counties break harder and for longer: in "
        f"{f['county_unknown_flagged']} county-years of "
        f"{f['county_unknown_first_year']}-{f['county_unknown_last_year']} "
        f"({f['county_unknown_counties']} counties, most often "
        f"{_and(list(bh.BORDER_COUNTIES.values()))} on the Tennessee border) more "
        f"than {UNKNOWN_SHARE_FLAG:.0%} of the live births plus fetal deaths "
        "have no recorded race or ethnicity of the mother, up to "
        f"{f['county_unknown_share_max']:.0%}. There the live births lack it more "
        "often than the fetal deaths, so, unlike Georgia's, those counties' "
        "race-group rates ran high: every nonzero race-group rate OASIS "
        f"published in those county-years ({f['county_flagged_group_rates']}) is "
        f"above the county's all-group rate (Ben Hill's black rate in 2009 was "
        f"{_county_pin('black')[RATE]:.1f}: {_county_pin('black')[FD]} fetal deaths, "
        f"{_county_pin('black')[DEN]} live births plus fetal deaths, against "
        f"{_county_pin('all')[RATE]:.1f} for all); they are NULL here. "
        f"{race_mask_sentence(f)} Compare a county's race-group "
        f"rates over time from {bh.RACE_COUNTY_SETTLED_FROM} only (at most "
        f"{f['county_unknown_share_max_settled']:.0%} since). mother_age is the "
        "mother's age at the delivery in OASIS's groups (10_14, 15_17, 18_19, "
        "then five-year groups to 40_44, and 45_55); the groups add up to all. "
        "Rates on few deliveries swing widely: the highest county fetal "
        f"mortality rate (all groups) is {_place(f['highest_county_rate'])}, and "
        f"the highest county rate of any row is {_any_row(f)}. {without:.0%} of "
        "rows with at least one fetal death have no rate (1-4 fetal deaths in "
        "small counties and groups, or a race group's denominator our mask "
        "NULLs). OASIS publishes every count, however "
        "small, and withholds rates on 1-4 fetal deaths (NULL here); the "
        "platform adds no small-cell suppression of its own (its race mask is "
        "a quality mask) and never recomputes a "
        "withheld rate. A place and group with neither live births nor fetal "
        f"deaths ({DEN} 0) has no rate (NULL): OASIS shows 0 there, but the rate "
        "is undefined and would rank as the lowest (our mask). Counties add up "
        "to Georgia, and the race groups (with race_unknown) and mother's ages "
        "to all, except a race group's counts in the place-years our race mask "
        "NULLs them: there a race group's counties fall short of Georgia's "
        "row. Not served: OASIS's SES-vulnerability rows (its SES rates "
        "here divide by each group's own live births plus fetal deaths, but the "
        "platform's demographics have no SES category yet); the fetal death page "
        "has no education, payer or sex breakdown. "
        f"{EXPECTED_YEARS[-1]} is the newest year. tract_geoid is always NULL."
    )


USAGE = (
    "For a place's fetal mortality rate pin demographic = 'all' and mother_age "
    f"= 'all' and read {RATE}; follow it over time (from {BREAK_YEAR}, the "
    "obstetric estimate) or compare places. For a race group pin mother_age = "
    "'all'; for a mother's age group pin demographic = 'all' (the two are never "
    f"crossed). Combine places or years by adding the counts: SUM({FD}) * 1000 "
    f"/ SUM({DEN}) within one group (never to rebuild a withheld rate); never "
    "add or average the rate. For a race group pool only rows with a "
    "denominator: the race mask NULLs it (and sometimes the fetal deaths) in "
    "some county-years, so a race group's sums across counties skip them. "
    "Live births are "
    f"{DEN} - {FD}. Read directly with DuckDB over Parquet."
)


def race_mask_sentence(f: dict) -> str:
    """Decision 11 in ``limitations``: the two-event rule."""
    m = f["race_mask"]
    return (
        "The rate counts two recorded events with the mother's race on each, so "
        "our mask (OASIS's own 20% threshold for missing items) measures the "
        "unknown share on each, on the mother_age = 'all' rows: where race or "
        "ethnicity is unknown for more than 20% of a place-year's fetal deaths, "
        "every race group's fetal deaths for that place and year are NULL; its "
        "denominator (which contains them) is NULL there and also where the "
        "mother's race is unknown for more than 20% of the live births (the "
        "county-years the births topic masks), and the rate goes with the "
        "denominator. Each group would miss its share of the unknowns, so its "
        "rate runs low or high with the recording. A place-year with no fetal "
        "deaths has no fetal deaths' share: its 0s stay. The all, mother's age "
        f"and race_unknown rows are kept. That covers {m['place_years']:,} "
        f"place-years ({m['first_year']}-{m['last_year']}, {m['counties']} "
        f"counties, {m['since_2013']} of them from 2013; never Georgia): "
        f"{m['by_fetal_deaths']:,} on the fetal deaths' share (a county's few "
        f"fetal deaths) and {m['by_births']:,} on the live births' "
        f"({m['by_births_only']:,} of them keep their fetal deaths)."
    )


def race_mask_meaning(f: dict, column: str = RATE) -> str:
    """Decision 11 in a column's ``null_meaning`` (the two-event rule)."""
    m = f["race_mask"]
    if column == FD:
        return (
            " NULL on every race group's row of a place-year whose fetal deaths "
            "are more than 20% race_unknown (our mask; "
            f"{m['by_fetal_deaths']:,} place-years)."
        )
    return (
        " NULL on every race group's row of a place-year whose fetal deaths or "
        "live births are more than 20% of unknown race (our mask; "
        f"{m['place_years']:,} place-years)."
    )


def rate_null_meaning(codes: dict[str, int], masked: int) -> str:
    """``null_meaning`` of the rate, worded from the OASIS codes present
    (``codes``: code -> rows, all years) and the mask's count."""
    parts = []
    for code in sorted((int(c) for c in codes), reverse=True):
        reason = rt.RATE_CODE_REASONS.get(code)
        if reason is None:
            raise ValueError(f"no wording for OASIS code {code}")
        parts.append(f"{reason} (code {code}, {codes[str(code)]:,} rows)")
    if masked:
        parts.append(
            f"no live births and no fetal deaths in the place and group ({DEN} "
            "0), where OASIS shows 0: the rate is undefined (our mask, "
            f"{masked:,} rows)"
        )
    return (
        "No rate: "
        + "; ".join(parts)
        + " (row counts are totals over all years). race_unknown rows never "
        "have one (our residual of fetal deaths only). Never recompute a "
        "withheld rate from the counts."
    )


def column_specs(codes: dict[str, int], f: dict) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    ga24 = f["georgia_2024"]
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2024,
            "description": (
                f"Calendar year of the fetal death (delivery), {YEARS_TEXT}; the "
                "live births are those of the same year."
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
                "non-Hispanic of unknown race; fetal deaths only). The race "
                "groups' fetal deaths add up to all, except in the place-years "
                "our race mask NULLs them. A race group's row has mother_age = "
                "'all' (never crossed)."
            ),
        },
        {
            "name": AGE,
            "type": "string",
            "nullable": False,
            "example": "all",
            "short_description": "Mother's age group at the delivery",
            "description": (
                "The mother's age at the delivery, OASIS's groups: all, 10_14, "
                "15_17, 18_19, 20_24, 25_29, 30_34, 35_39, 40_44 and 45_55 (to 55 "
                "inclusive). The groups add up to all. A mother's age row has "
                "demographic = 'all' (never crossed)."
            ),
        },
        {
            "name": RATE,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "short_description": "Fetal deaths per 1,000 live births plus fetal deaths",
            "null_meaning": rate_null_meaning(codes, f["no_deliveries_masked"])
            + race_mask_meaning(f),
            "description": (
                "OASIS's fetal mortality rate: fetal deaths (20+ weeks) per "
                "1,000 live births plus fetal deaths of the place, year and group "
                f"({FD} x 1,000 / {DEN}, reproduced on every row). Combine places "
                f"as SUM({FD}) * 1000 / SUM({DEN}) over rows where both are "
                "published (the race mask NULLs a race group's denominator, and "
                "sometimes its fetal deaths); never add or average it across "
                "rows. 0 where there were no fetal deaths; NULL on 1-4 "
                "fetal deaths (withheld) or no deliveries. Lower from "
                f"{BREAK_YEAR} (the obstetric estimate; see limitations). Georgia "
                f"2024: {ga24[RATE]} ({ga24[FD]} fetal deaths, {ga24[DEN]:,} live "
                "births plus fetal deaths). The highest county rate (all groups), "
                f"{_place(f['highest_county_rate'])}, and of any row, "
                f"{_any_row(f)}, are preserved as published: rates on few "
                "deliveries."
            ),
        },
        {
            "name": FD,
            "type": "int64",
            "unit": "count",
            # Decision 11 NULLs race groups' counts.
            "nullable": True,
            "metric_component": "numerator",
            "null_meaning": race_mask_meaning(f, FD).strip()
            + " The all, mother's age and race_unknown rows always carry it.",
            "description": (
                "Fetal deaths at 20 or more weeks of gestation to mothers "
                "resident in the place, in the group. OASIS publishes every "
                "count, however small. race_unknown is our subtraction from "
                f"OASIS's counts. Georgia 2024: {ga24[FD]}."
            ),
        },
        {
            "name": DEN,
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "null_meaning": (
                "NULL on race_unknown rows (our residual of fetal deaths; no "
                "rate)." + race_mask_meaning(f, DEN)
            ),
            "description": (
                "Live births plus fetal deaths of the place, year and group, the "
                "rate's denominator: OASIS's live births (its births module; the "
                "mother's race and age, as in the births topic) plus "
                f"{FD}, our sum. Live births are this minus {FD}. 0 where the "
                "group had neither, whose rate is then NULL. Georgia 2024: "
                f"{ga24[DEN]:,}."
            ),
        },
    ]


# =============================================================================
# 9. Quality checks (§15b)
# =============================================================================


def _sum_check(name: str, col: str, axis: str, parts: list[str], pin: str) -> dict:
    """``col`` of ``parts`` (values of ``axis``) adds to the ``all`` row's, in
    every place and year (``pin``: the other one-way column held at all)."""
    in_list = ", ".join(f"'{p}'" for p in parts)
    return {
        "name": name,
        "description": (
            f"{col}: the {axis} values {', '.join(parts)} add up to all (where "
            "every part is published: the race mask NULLs race groups)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, county_fips, "
            f"SUM(CASE WHEN {axis} = 'all' THEN {col} END) AS total, "
            f"SUM(CASE WHEN {axis} IN ({in_list}) THEN {col} END) AS parts, "
            f"COUNT(CASE WHEN {axis} IN ({in_list}) THEN 1 END) AS n, "
            f"COUNT(CASE WHEN {axis} IN ({in_list}) THEN {col} END) AS k "
            f"FROM {{object}} WHERE {pin} = 'all' GROUP BY year, county_fips) "
            f"WHERE n <> {len(parts)} OR (k = n AND (total IS NULL OR parts IS "
            "NULL OR total <> parts))"
        ),
        "mustBe": 0,
    }


def _counties_add_up(name: str, col: str, description: str) -> dict:
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, demographic, {AGE}, "
            f"SUM(CASE WHEN county_fips IS NULL THEN {col} END) AS state, "
            f"SUM(CASE WHEN county_fips IS NOT NULL THEN {col} END) AS counties, "
            f"COUNT(CASE WHEN county_fips IS NOT NULL AND {col} IS NULL THEN 1 "
            f"END) AS masked FROM {{object}} WHERE {col} IS NOT NULL OR "
            f"demographic <> '{rt.RACE_UNKNOWN}' GROUP BY year, demographic, {AGE}) "
            "WHERE masked = 0 AND (state IS NULL OR counties IS NULL OR state <> "
            "counties)"
        ),
        "mustBe": 0,
    }


def race_mask_together_check() -> dict:
    """Decision 11 on gold, beyond the two halves' own checks: each column is
    masked on all seven race groups of a place-year or none, the fetal deaths
    only with the denominator (which contains them), the rate with it."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    seven = len(rt.KNOWN_RACE_GROUPS)
    return {
        "name": "race_groups_masked_together",
        "description": (
            "Where the race mask NULLs a column it NULLs it on all seven race "
            "groups of the place-year or none; fetal deaths are NULL only with "
            "the denominator, and the rate is NULL wherever the denominator is."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, COUNT(*) - "
            f"COUNT({FD}) AS masked_fd, COUNT(*) - COUNT({DEN}) AS masked_den, "
            f"SUM(CASE WHEN ({FD} IS NULL AND {DEN} IS NOT NULL) OR ({DEN} IS "
            f"NULL AND {RATE} IS NOT NULL) THEN 1 ELSE 0 END) AS partial FROM "
            f"{{object}} WHERE {AGE} = 'all' AND demographic IN ({groups}) "
            f"GROUP BY year, county_fips) WHERE masked_fd NOT IN (0, {seven}) OR "
            f"masked_den NOT IN (0, {seven}) OR partial > 0"
        ),
        "mustBe": 0,
    }


def fd_null_check() -> dict:
    """The fetal deaths' half, converse (the all and race_unknown fetal
    deaths are never masked, so the share is read back everywhere): a race
    group's fetal deaths are NULL only where the place-year's are more than
    20% race_unknown."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    return {
        "name": "fetal_deaths_null_only_where_mostly_unknown",
        "description": (
            f"{FD} is NULL only on a race group's row of a place-year whose fetal "
            "deaths are more than 20% race_unknown (our mask); a place-year with "
            "no fetal deaths keeps its 0s."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object} f LEFT JOIN (SELECT year, county_fips, "
            f"MAX(CASE WHEN demographic = 'all' THEN {FD} END) AS fd_all, "
            f"MAX(CASE WHEN demographic = '{rt.RACE_UNKNOWN}' THEN {FD} END) AS "
            f"fd_unknown FROM {{object}} WHERE {AGE} = 'all' GROUP BY year, "
            "county_fips) t ON f.year = t.year AND f.county_fips IS NOT DISTINCT "
            f"FROM t.county_fips WHERE f.{FD} IS NULL AND NOT (f.demographic IN "
            f"({groups}) AND t.fd_all > 0 AND t.fd_unknown * 5 > t.fd_all)"
        ),
        "mustBe": 0,
    }


def births_half_check() -> dict:
    """The live births' half (data-review-claude Fix 1): where a place-year's
    race groups carry a denominator, the mother's race is unknown for at
    most 20% of its live births (denominator minus fetal deaths)."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    births = f"{DEN} - {FD}"
    return {
        "name": "race_groups_masked_where_births_mostly_unknown",
        "description": (
            "No race group's denominator or rate where the mother's race or "
            "ethnicity is unknown for more than 20% of the place-year's live "
            f"births ({DEN} - {FD}: all minus the seven groups'; our mask)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, "
            f"MAX(CASE WHEN demographic = 'all' THEN {births} END) AS b_all, "
            f"SUM(CASE WHEN demographic IN ({groups}) THEN {births} END) AS b_grp, "
            f"COUNT(CASE WHEN demographic IN ({groups}) THEN {DEN} END) AS k "
            f"FROM {{object}} WHERE {AGE} = 'all' GROUP BY year, county_fips) "
            "WHERE k > 0 AND b_all > 0 AND (b_all - b_grp) * 5 > b_all"
        ),
        "mustBe": 0,
    }


def denominator_null_check(f: dict) -> dict:
    """The live births' half, converse (round 2, 2026-10-30): a race group's
    denominator is NULL exactly where its fetal deaths' share (read back from
    gold) is over 20% or on the place-years the live births' share masked,
    listed here because that share cannot be read back from masked rows
    (the YPLL topics' pattern; the births topic's 97, checked every run)."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    masked = f["race_mask"]["births_place_years"]
    return {
        "name": "denominator_null_only_where_race_mostly_unknown",
        "description": (
            f"A race group's {DEN} is NULL exactly where the place-year's fetal "
            "deaths are more than 20% race_unknown or on the "
            f"{len(masked)} place-years whose live births are more than 20% of "
            "unknown race or ethnicity of the mother (our mask; the births "
            "topic's county-years, listed here because that share cannot be read "
            "back from the masked rows), and published everywhere else."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} f LEFT JOIN "
            f"{bh.masked_place_years_sql(masked)} ON f.year = m.y AND "
            "f.county_fips IS NOT DISTINCT FROM m.c LEFT JOIN (SELECT year, "
            f"county_fips, MAX(CASE WHEN demographic = 'all' THEN {FD} END) AS "
            f"fd_all, MAX(CASE WHEN demographic = '{rt.RACE_UNKNOWN}' THEN {FD} "
            f"END) AS fd_unknown FROM {{object}} WHERE {AGE} = 'all' GROUP BY "
            "year, county_fips) t ON f.year = t.year AND f.county_fips IS NOT "
            f"DISTINCT FROM t.county_fips WHERE f.demographic IN ({groups}) AND "
            f"((f.{DEN} IS NULL) <> (m.y IS NOT NULL OR (t.fd_all > 0 AND "
            "t.fd_unknown * 5 > t.fd_all)))"
        ),
        "mustBe": 0,
    }


def county_bounded_checks() -> list[dict]:
    """Round-2 Fix 1: the race groups' county sums the add-up checks skip
    where the race mask NULLs a county, bounded (``_births``' shared form):
    fetal deaths by the masked counties' known-race fetal deaths, the
    denominator by their all-group denominators."""
    where = f"{AGE} = 'all'"
    return [
        bh.race_counties_bounded_check(
            FD,
            name="race_group_counties_bounded_by_georgia",
            description=(
                "For each race group and year: Georgia's fetal deaths minus the "
                "counties' published ones lie between 0 and the masked counties' "
                "fetal deaths of known race (all minus race_unknown), so 0 where "
                "the race mask NULLs no county's: there the race groups' "
                "counties add up to Georgia."
            ),
            where=where,
        ),
        bh.race_counties_bounded_check(
            DEN,
            name="race_group_county_denominators_bounded_by_georgia",
            description=(
                "For each race group and year: Georgia's live births plus fetal "
                "deaths minus the counties' published ones lie between 0 and "
                "the masked counties' all-group denominators, so 0 where the "
                "race mask NULLs no county's: there the race groups' county "
                "denominators add up to Georgia's."
            ),
            where=where,
            cap=f"MAX(CASE WHEN demographic = 'all' THEN {DEN} END)",
        ),
    ]


def quality_checks(f: dict) -> list[dict]:
    known = list(rt.KNOWN_RACE_GROUPS)
    return [
        {
            "name": "rate_is_fetal_deaths_per_1000_deliveries",
            "description": (
                f"{RATE} = {FD} x 1,000 / {DEN} wherever both are published and "
                "the denominator is above 0 (the components the key metric "
                "declares)."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {RATE} IS NOT NULL AND "
                f"{DEN} > 0 AND ABS({RATE} - {FD} * 1000.0 / {DEN}) > "
                f"1e-6 * GREATEST(1, {RATE})"
            ),
            "mustBe": 0,
        },
        {
            "name": "fetal_deaths_within_denominator",
            "description": f"{FD} never exceeds {DEN} (it is part of it).",
            "dimension": "consistency",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {DEN} < {FD}",
            "mustBe": 0,
        },
        {
            "name": "rate_withheld_on_1_to_4_fetal_deaths",
            "description": "OASIS withholds rates on 1-4 fetal deaths: NULL.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {FD} BETWEEN 1 AND 4 "
                f"AND {RATE} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "rate_published_unless_withheld",
            "description": (
                "Every row but race_unknown has a rate unless it has 1-4 fetal "
                "deaths, a denominator of 0 or a denominator the race mask NULLs "
                "(OASIS uses no other code here)."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {RATE} IS NULL AND "
                f"demographic <> '{rt.RACE_UNKNOWN}' AND {FD} NOT BETWEEN 1 AND 4 "
                f"AND {DEN} <> 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "zero_fetal_deaths_zero_rate",
            "description": (
                "A group with no fetal deaths has a rate of 0 where published "
                "(NULL where it also had no live births)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {FD} = 0 AND "
                f"COALESCE({RATE}, 0) <> 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "no_rate_without_deliveries",
            "description": (
                f"No rate where {DEN} is 0: OASIS shows 0 there, which is "
                "undefined, so the rate is NULL (our mask)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {DEN} = 0 "
                f"AND {RATE} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "denominator_null_exactly_on_race_unknown",
            "description": (
                f"{DEN} is NULL on every race_unknown row (our residual of fetal "
                "deaths) and wherever the fetal deaths are, and elsewhere only "
                "on a race group's rows the race mask NULLs; present on every "
                "other row."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE "
                f"((demographic = '{rt.RACE_UNKNOWN}' OR {FD} IS NULL) AND {DEN} IS "
                f"NOT NULL) OR ({DEN} IS NULL AND demographic NOT IN "
                f"('{rt.RACE_UNKNOWN}', {', '.join(repr(g) for g in known)}))"
            ),
            "mustBe": 0,
        },
        {
            "name": "race_unknown_has_no_rate",
            "description": "race_unknown is a count of fetal deaths only: no rate.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE demographic = "
                f"'{rt.RACE_UNKNOWN}' AND {RATE} IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "one_way_breakdowns",
            "description": (
                "demographic and mother_age are never crossed: a row has at "
                "least one of them at all."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE demographic <> 'all' AND "
                f"{AGE} <> 'all'"
            ),
            "mustBe": 0,
        },
        _sum_check(
            "race_groups_add_to_all",
            FD,
            "demographic",
            [*known, rt.RACE_UNKNOWN],
            AGE,
        ),
        _sum_check(
            "mother_ages_add_to_all", FD, AGE, list(bh.AGE_GROUPS), "demographic"
        ),
        _sum_check(
            "mother_age_denominators_add_to_all",
            DEN,
            AGE,
            list(bh.AGE_GROUPS),
            "demographic",
        ),
        {
            "name": "race_group_denominators_within_all",
            "description": (
                "The seven race groups' live births plus fetal deaths add to no "
                "more than all's (the rest have no recorded race or ethnicity "
                "of the mother)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, "
                f"MAX(CASE WHEN demographic = 'all' AND {AGE} = 'all' THEN {DEN} "
                "END) AS total, "
                f"SUM(CASE WHEN demographic IN ({', '.join(repr(g) for g in known)}) "
                f"THEN {DEN} END) AS parts FROM {{object}} GROUP BY year, county_fips) "
                "WHERE total IS NULL OR parts > total"
            ),
            "mustBe": 0,
        },
        _counties_add_up(
            "counties_add_to_georgia",
            FD,
            "County fetal deaths add up to Georgia's (where every county's is "
            "published: the race mask NULLs race groups' in some county-years, "
            "skipped; race_group_counties_bounded_by_georgia bounds those).",
        ),
        rt.unknown_race_check(FD, list(FD_MASK_COLUMNS), total_where=f"{AGE} = 'all'")
        | {
            "description": (
                "No race group's fetal deaths, denominator or rate where the "
                "place-year's fetal deaths are more than 20% race_unknown (our "
                "mask; the live births' half: "
                "race_groups_masked_where_births_mostly_unknown)."
            )
        },
        fd_null_check(),
        births_half_check(),
        denominator_null_check(f),
        race_mask_together_check(),
        _counties_add_up(
            "county_denominators_add_to_georgia",
            DEN,
            "County live births plus fetal deaths add up to Georgia's for every "
            "group with a denominator (where every county's is published: the "
            "race mask NULLs race groups' in some county-years, skipped; "
            "race_group_county_denominators_bounded_by_georgia bounds those), "
            "so there the pooled rate of all counties is Georgia's.",
        ),
        *county_bounded_checks(),
        {
            "name": "full_grid_every_year",
            "description": (
                f"Every year has {NUM_PLACES} places x ({len(bh.DEMOGRAPHICS)} "
                f"groups + {len(bh.AGE_GROUPS)} mother's ages) = {ROWS_PER_YEAR:,} "
                "rows."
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
        source=f"{rt.SOURCE}, Fetal Deaths; live births: OASIS Births module",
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
        pooled_min_count=rt.pooled_min_count("fetal deaths"),
        search_aliases={
            "en": [
                "stillbirths",
                "stillborn babies",
                "fetal mortality",
                "pregnancy loss",
                "deaths before birth",
                "babies dying before birth",
                "fetal death counts",
                "maternal age stillbirth",
            ],
            "es": [
                "mortinatos",
                "nacidos muertos",
                "muerte fetal",
                "muertes fetales",
                "mortalidad fetal",
                "defunciones fetales",
                "pérdida del embarazo",
                "bebés mortinatos",
                "muertes antes del nacimiento",
            ],
        },
    )


# =============================================================================
# 10. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    years = rt.check_bronze_years(SPEC, EXPECTED_YEARS)
    bh.check_bronze_years(EXPECTED_YEARS)  # the births cover the same years
    gold, codes = build_gold(manifest, years)
    # The §4b mask (no rate without deliveries, decision 6) ran per year and
    # is on the manifest. OASIS's figures (pins, breaks) are checked first,
    # then our race mask (Shane, 2026-10-29, decision 11).
    pre = facts(gold, manifest)
    gold, race_mask = mask_race(gold, manifest)
    f = masked_facts(gold, manifest, pre, race_mask)

    spike_result = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(gold, required_non_null=["year", "demographic", AGE])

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

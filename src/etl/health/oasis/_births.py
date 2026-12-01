"""Shared logic for the OASIS Births module topics (``dtt_birth``).

OASIS's Births page (``https://oasis.state.ga.us/dtt/birth``) feeds several
gold topics, one per measure family (the bronze report's Measure-Family
Assessment): ``births`` (built 2026-10-29 with this module), and planned
``birth_outcomes``, ``prenatal_care``, ``maternal_tobacco_use``,
``breastfeeding`` and ``births_by_payer``. Each reads the same responses; this
module holds what they share and the rate-topic helper
(``_rate_topic.py``) does not cover:

- **Reading.** One response per year and breakdown (``none``, ``race-eth``,
  ``mage``, ``payer``, ``ses``; no cause list, no geography batches), decoded
  through ``_rate_topic.decode_file`` (``_dtt.decode``): ``null`` is zero, a
  negative value a code. The module returns its whole value list twice; the
  decoder reads the first copy and checks the second against it
  (src/etl/health/CLAUDE.md, "Summary rows").
- **Summary rows** are cross-checks only (:func:`check_summary_rows`):
  ``County Summary`` equals ``Georgia`` on every kept measure; each
  ``Selected ... Total`` (races, ethnicities, mother's ages, payers, SES)
  equals its list's ``All ...`` row on every kept measure.
- **Breakdowns are one-way** (never crossed), so a topic's rows are the
  ``none`` totals plus, separately, the race groups and the mother's age
  groups (:func:`build_one_way_year`): a race row has ``mother_age = 'all'``
  and a mother's-age row ``demographic = 'all'``. The race x ethnicity
  ``All x All`` row and the ``All Mothers Reproductive`` row repeat the
  ``none`` request; they are cross-checked, then dropped.
- **Race groups** follow the platform convention through the rate helper's
  :func:`~src.etl.health.oasis._rate_topic.race_eth_rows` (``hispanic`` of
  any race; the six non-Hispanic groups) with the race x ethnicity identities
  checked (:func:`~src.etl.health.oasis._rate_topic.check_race_eth_identities`);
  :func:`add_race_unknown` appends ``race_unknown`` = the total minus the
  seven groups for each count measure (NULL where a component is coded: a
  residual never undoes a suppression), every other measure NULL. Births
  carry the **mother's** race and ethnicity.
- **Mother's age** (``mother_age``): the page's ``Mothers Age Groups`` list,
  pinned (:data:`MOTHER_AGE_CODES`, :func:`check_page_mother_ages`); the
  groups add up to ``all`` on every count measure the topic names
  (:func:`check_mother_ages_add_up`; births: every place and year).
- **Populations** for checks and masks: :func:`read_female_population` (the
  population module's female rows by OASIS age band: the denominators of the
  birth rate's age groups and of the general fertility rate) and
  ``_rate_topic.read_population`` (each platform group's residents, all ages
  and both sexes, for :func:`mask_no_residents`).
- **Finishing**: :func:`finish_year` (harmonize, collision guard, dedup,
  geography nulling) and :func:`export_by_year`, as the rate topics do.
- **Prose and pins** every births topic shares: the scope sentence, the
  mother's race and age sentences, and the 2007-2008 race recording break
  (:func:`race_break_facts`, :func:`race_break_prose`,
  :data:`RACE_BREAK_PINS`), whose figures are the same births in every topic
  that carries ``num_births``. The county figures it quotes are OASIS's,
  pinned before the race mask; :data:`RACE_MASKED_NOTE` (every caller's by
  default, the 2026-10-30 round-2 reviews) says those county-years' race
  groups are NULL here.
- **Checks** the family shares (the 2026-10-30 round-2 reviews):
  :func:`race_counties_bounded_check` keeps a race group's county sums
  tested where the race mask NULLs some counties, and
  :func:`masked_place_years_sql` lists masked place-years for a converse
  check where the share cannot be read back from gold.

What a sibling wires (``births`` is the worked example):

- its measures (OASIS measure -> gold column) and which are counts;
- per year :func:`build_one_way_year`, then its own rate or percent handling
  (populations, masks, codes), ``_rate_topic.attach_geography`` with
  :func:`county_fips_map`, :func:`record_year` and :func:`finish_year`;
- pins on its gold, :func:`export_by_year`, the contract (the shared
  sentences inside Data Talk's 500-character cut where they matter).

Not here: payer shares (``births_by_payer`` uses ``_payer.py`` with
``causes=None``), SES rows (they stay in bronze until a topic proves them
valid), and percent-specific rules (each percent excludes records with an
unknown value from its own denominator, so births is never its
``metric_component`` denominator: OASIS definitions page).
"""

from __future__ import annotations

import gc
import json
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _rate_topic as rt
from src.utils.crosswalks import load_counties_dimension
from src.utils.demographics import DEMOGRAPHIC_ALIASES
from src.utils.transformers import (
    HEALTH_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
)
from src.utils.validators import HEALTH_DOMAIN_CONFIG

# =============================================================================
# Constants
# =============================================================================

BIRTH_DIR = rt.OASIS_ROOT / "dtt_birth"
MODULE = "birth"
GEO = rt.GEO
CODE = rt.CODE

# Every year bronze holds from 2000 on (src/etl/health/CLAUDE.md); a new year
# stops the run until each topic's dated prose names it.
EXPECTED_YEARS: tuple[int, ...] = tuple(range(2000, 2026))
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"
NEWEST_YEAR_ADDED = "2026-04-30"  # 2025 births added to OASIS (catalog A2)

SOURCE = f"{rt.SOURCE}, Births"
SOURCE_URL = "https://oasis.state.ga.us/dtt/birth"
DEFINITIONS_URL = "https://oasis.state.ga.us/dtt/content/DefBirth.html"

BIRTHS_MEASURE = "Births"
BIRTHS_COL = "num_births"

AGE_DIM = "Age"  # OASIS's row dimension for the mother's age
MOTHER_AGE_COL = "mother_age"
AGE_LIST = "Mothers Age Groups"  # the page's age list (agesBirth.json key)
# The page's Mothers Age Groups, in its order (agesBirth.json), -> gold code.
# OASIS's own total is labelled "All Mothers Ages" on the page.
MOTHER_AGE_CODES: dict[str, str] = {
    "All Mothers Reproductive": "all",
    "10 - 14": "10_14",
    "15 - 17": "15_17",
    "18 - 19": "18_19",
    "20 - 24": "20_24",
    "25 - 29": "25_29",
    "30 - 34": "30_34",
    "35 - 39": "35_39",
    "40 - 44": "40_44",
    "45 - 55": "45_55",
}
MOTHER_AGES: tuple[str, ...] = tuple(MOTHER_AGE_CODES.values())
AGE_GROUPS: tuple[str, ...] = MOTHER_AGES[1:]

# Demographics a births topic carries on `demographic` (no sex list: births
# have none).
DEMOGRAPHICS: tuple[str, ...] = ("all", *rt.RACE_GROUPS)

# OASIS's "All ..." row and "Selected ... Total" row of each list the module
# can break down by.
LIST_TOTALS: dict[str, tuple[str, str]] = {
    "Race": rt.LIST_TOTALS["Race"],
    "Ethnicity": rt.LIST_TOTALS["Ethnicity"],
    AGE_DIM: ("All Mothers Reproductive", "Selected Ages Total"),
    "Payor": ("All Payors", "Selected Payors Total"),
    "SES Vulnerability": (
        "All Social Vulnerability Indexes",
        "Selected SES Vulnerability Total",
    ),
}

# The population module's female age rows (age-sex request) that make up
# each band a births topic divides by. OASIS's own denominators: the birth
# rate's age groups (10-14 ... 40-44 are exact bands of the population
# module) and the general fertility rate (females 15-44). The birth rate's
# 45-55 group and its all-ages denominator (females 10-55) include age 55,
# which the module's five-year bands cannot give: 45_54 and 10_54 are lower
# bounds for them, 45_59 and 10_59 upper bounds.
_POP_AGES = {
    "10_14": ("10-14 years",),
    "15_17": ("15-17 years",),
    "18_19": ("18-19 years",),
    "20_24": ("20-24 years",),
    "25_29": ("25-29 years",),
    "30_34": ("30-34 years",),
    "35_39": ("35-39 years",),
    "40_44": ("40-44 years",),
    "45_49": ("45-49 years",),
    "50_54": ("50-54 years",),
    "55_59": ("55-59 years",),
}
FEMALE_BANDS: dict[str, tuple[str, ...]] = {
    **{k: v for k, v in _POP_AGES.items() if k in AGE_GROUPS},
    "15_44": tuple(a for k in AGE_GROUPS[1:8] for a in _POP_AGES[k]),
    "45_54": _POP_AGES["45_49"] + _POP_AGES["50_54"],
    "45_59": _POP_AGES["45_49"] + _POP_AGES["50_54"] + _POP_AGES["55_59"],
    "10_54": tuple(a for k, ages in _POP_AGES.items() if k != "55_59" for a in ages),
    "10_59": tuple(a for ages in _POP_AGES.values() for a in ages),
}
# Mother's age groups whose birth rate the female band reproduces exactly.
EXACT_BANDS: tuple[str, ...] = AGE_GROUPS[:-1]  # 10_14 ... 40_44

NO_RESIDENTS_REASON = (
    "no residents in the group in the place (OASIS's population module, all "
    "ages): OASIS shows a rate of 0 (its null, zero), but a rate on no "
    "population is undefined; NULL, count kept as published (0)"
)
NO_RESIDENTS_EVENTS_NOTE = "no_residents_rows_with_births"

# The rates' own ages (the pregnancies' decision 5b, Shane 2026-10-29 for
# births too): the population module's age rows (age-race-eth response, both
# sexes) whose sum bounds a birth or pregnancy rate's denominator from above
# (females 10-55 are among the residents aged 10-59), the column holding it,
# and the reason on each masked-value event.
AGES_10_59 = FEMALE_BANDS["10_59"]
POP_10_59 = "population_10_59"
NO_AGES_REASON = (
    "no residents aged 10-59 in the group in the place (OASIS's population "
    "module, age x race x ethnicity, both sexes), so no females of the rate's "
    "ages (10-55): OASIS shows a rate of 0 (its null, zero), but a rate on no "
    "population is undefined; NULL, count kept as published (0)"
)


# =============================================================================
# Page list and bronze years
# =============================================================================


@dataclass(frozen=True)
class Source:
    """An OASIS module read one-way the births way (``none``, ``race-eth``,
    ``mage``): the Births module by default; ``pregnancies`` and
    ``fetal_deaths`` pass their own. Also what
    ``_rate_topic.check_bronze_years`` reads (directory, module, first year).

    ``geography_file``: the page's geography list (``config/data``);
    ``not_counties``: its entries besides Georgia and Rural / Non-Rural that
    are no county (the Pregnancies page's Unknown Georgia County)."""

    bronze_dir: Path = BIRTH_DIR
    module: str = MODULE
    first_year: int = rt.FIRST_YEAR
    geography_file: str = "geographies.json"
    not_counties: tuple[str, ...] = ()


BIRTHS_SOURCE = Source()
_Source = Source  # the name before the second helper pass


def check_bronze_years(
    expected: Sequence[int] = EXPECTED_YEARS, source: Source = BIRTHS_SOURCE
) -> tuple[int, ...]:
    """Years bronze holds from 2000; stop unless they are the pinned span."""
    return rt.check_bronze_years(source, expected)


def check_page_mother_ages(bronze_dir: Path = BIRTH_DIR) -> list[str]:
    """Stop unless the page's Mothers Age Groups are :data:`MOTHER_AGE_CODES`'s
    labels, in order. Returns the list (for the manifest)."""
    path = bronze_dir / "config" / "data" / "agesBirth.json"
    served = [a["value"] for a in json.loads(path.read_text())[AGE_LIST]]
    if served != list(MOTHER_AGE_CODES):
        raise ValueError(
            f"{AGE_LIST}: the page lists {served}; update MOTHER_AGE_CODES and "
            "the prose."
        )
    return served


def county_fips_map(source: Source = BIRTHS_SOURCE) -> dict[str, str]:
    """County name -> FIPS from the page's geography list, cross-checked
    against the counties dimension: every one of the 159 counties, each FIPS
    naming the same county. Georgia, Rural / Non-Rural and
    ``source.not_counties`` are not counties. The rate helper's check where
    the page uses ``geographies.json``."""
    if source.geography_file == "geographies.json" and not source.not_counties:
        return rt.county_fips_map(source.bronze_dir)
    path = source.bronze_dir / "config" / "data" / source.geography_file
    skip = (rt.STATE, "Rural", "Nonrural", *source.not_counties)
    entries = {
        g["value"]: g["fips"]
        for g in json.loads(path.read_text())["Counties"]
        if g["value"] not in skip
    }
    dim = load_counties_dimension()
    names = dict(zip(dim["county_fips"], dim["county_name"], strict=True))
    wrong = {n: f for n, f in entries.items() if names.get(f) != n}
    if wrong or len(entries) != dim.height:
        raise ValueError(
            f"{path.name} vs counties dimension: {len(entries)} counties, "
            f"mismatched {wrong}"
        )
    return entries


# =============================================================================
# Reading one breakdown
# =============================================================================


@dataclass
class BirthYearCounts:
    """Row accounting for one year, recorded by :func:`record_year`."""

    bronze_rows: int = 0
    summary_rows: int = 0
    unused_race_eth_rows: int = 0
    duplicate_total_rows: int = 0
    race_unknown_rows: int = 0
    # Georgia's births of unknown race (every ethnicity), for
    # check_unknown_race_years (the first count column of the topic).
    unknown_race_births: int = 0
    files: list[tuple[str, str, int]] = field(default_factory=list)


def require_equal(
    left: pl.DataFrame,
    right: pl.DataFrame,
    on: list[str],
    cols: list[str],
    what: str,
    where: str,
) -> int:
    """Stop unless ``left`` and ``right`` agree on ``cols`` (NULL-aware, to
    1e-9 relative); returns the rows compared."""
    if left.height != right.height:
        raise ValueError(f"{where}: {what}: {left.height} rows vs {right.height}")
    if not on:  # one row each (a response with no breakdown)
        left, right, on = left.with_row_index("_i"), right.with_row_index("_i"), ["_i"]
    joined = left.join(right, on=on, how="full", suffix="_r", coalesce=True)
    bad = pl.lit(False)
    for c in cols:
        a, b = pl.col(c), pl.col(f"{c}_r")
        bad = (
            bad
            | (a.is_null() != b.is_null())
            | (
                a.is_not_null()
                & ((a - b).abs() > 1e-9 * pl.max_horizontal(1.0, a.abs()))
            )
        )
    mismatched = joined.filter(bad)
    if mismatched.height:
        raise ValueError(
            f"{where}: {what} differs on {mismatched.height} rows: {mismatched.head(5)}"
        )
    return left.height


def _add_check(checks: dict[str, int], name: str, n: int) -> None:
    checks[name] = checks.get(name, 0) + n


def check_summary_rows(
    frame: pl.DataFrame, value_cols: Sequence[str], where: str, checks: dict[str, int]
) -> None:
    """OASIS's summary rows of one response, cross-checked; stop on a mismatch.

    ``County Summary`` (the total over the selected places) equals the
    ``Georgia`` row; each ``Selected ... Total`` equals its list's ``All ...``
    row. Both on every kept measure (counts, rates, percents, codes as NULL).
    """
    dims = [c for c in frame.columns if c in (GEO, *LIST_TOTALS)]
    others = [d for d in dims if d != GEO]
    cols = list(value_cols)
    if (frame[GEO] == rt.COUNTY_SUMMARY).any():
        _add_check(
            checks,
            "county_summary_equals_georgia",
            require_equal(
                frame.filter(pl.col(GEO) == rt.COUNTY_SUMMARY).select(others + cols),
                frame.filter(pl.col(GEO) == rt.STATE).select(others + cols),
                others,
                cols,
                "County Summary vs Georgia",
                where,
            ),
        )
    for dim, (total, selected) in LIST_TOTALS.items():
        if dim not in frame.columns:
            continue
        if not (frame[dim] == selected).any():
            raise ValueError(f"{where}: no {selected} row")
        rest = [d for d in dims if d != dim]
        _add_check(
            checks,
            f"selected_total_equals_all_{dim.lower().replace(' ', '_')}",
            require_equal(
                frame.filter(pl.col(dim) == selected).select(rest + cols),
                frame.filter(pl.col(dim) == total).select(rest + cols),
                rest,
                cols,
                f"{selected} vs {total}",
                where,
            ),
        )


# A topic's own check of each decoded response: (frame, request, file name).
ResponseCheck = Callable[[pl.DataFrame, dict, str], None]


def read_breakdown(
    year: int,
    breakdown: str,
    measures: Mapping[str, str],
    count_cols: Sequence[str],
    checks: dict[str, int],
    counts: BirthYearCounts,
    rules=None,
    *,
    source: Source = BIRTHS_SOURCE,
    check_response: ResponseCheck | None = None,
) -> pl.DataFrame:
    """One year's response for ``breakdown``, summaries checked and dropped.

    Columns: ``Geography``, the breakdown's row dimensions, and per measure
    its value and ``__code``. For ``race-eth`` the race x ethnicity identities
    are checked on each count column. ``source``: the module (births by
    default); ``check_response``: the topic's own check of each decoded
    response (its request, its counts), run first.
    """
    if rules is None:
        rules = rt.page_rules(source.bronze_dir, source.module)
    (path,) = rt.response_files(source.bronze_dir, source.module, year, breakdown, None)
    frame, request = rt.decode_file(path, rules, measures, year=year)
    if check_response is not None:
        check_response(frame, request, path.name)
    where = f"{year}/{path.name}"
    counts.bronze_rows += frame.height
    counts.files.append((where, breakdown, frame.height))
    value_cols = list(measures.values())
    check_summary_rows(frame, value_cols, path.name, checks)
    body = frame.filter(~pl.col("is_summary"))
    if breakdown == "race-eth":
        for col in count_cols:
            _add_check(
                checks,
                f"race_eth_identities_{col}",
                rt.check_race_eth_identities(body, [GEO], col, path.name),
            )
    counts.summary_rows += frame.height - body.height
    return body.drop("is_summary")


# =============================================================================
# One year at the platform grain (one-way breakdowns)
# =============================================================================


def _record_demographic_slice(manifest: TransformManifest) -> None:
    """The effective DEMOGRAPHIC_ALIASES slice (transform-topic 4.3a): the
    race x ethnicity pairs become labels (``RACE_ETH_LABELS``); ``Race
    Unknown`` labels the computed residual."""
    labels = sorted({*rt.RACE_ETH_LABELS.values(), rt.RACE_UNKNOWN_LABEL})
    slice_ = {lab: DEMOGRAPHIC_ALIASES[lab.upper()] for lab in labels}
    bronze = pl.Series(labels)
    manifest.record_categorical(
        "demographic", slice_, bronze, bronze.replace_strict(slice_)
    )


def mother_age_rows(frame: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """OASIS's ``Age`` labels -> ``mother_age`` codes; stop on any other label
    or a missing one (the list is pinned)."""
    seen = set(frame[AGE_DIM].unique())
    unknown = sorted(seen - set(MOTHER_AGE_CODES))
    missing = sorted(set(MOTHER_AGE_CODES) - seen)
    if unknown or missing:
        raise ValueError(f"mother's age labels: unknown {unknown}, missing {missing}")
    mapped = frame.with_columns(
        pl.col(AGE_DIM).replace_strict(MOTHER_AGE_CODES).alias(MOTHER_AGE_COL)
    )
    manifest.record_categorical(
        MOTHER_AGE_COL, MOTHER_AGE_CODES, mapped[AGE_DIM], mapped[MOTHER_AGE_COL]
    )
    return mapped.drop(AGE_DIM)


def add_race_unknown(
    frame: pl.DataFrame, count_cols: Sequence[str], keys: Sequence[str] = (GEO,)
) -> tuple[pl.DataFrame, int]:
    """Append ``race_unknown`` (``mother_age = 'all'``): for each count column
    the ``all`` count minus the seven race groups; every other measure NULL.

    NULL wherever the total or any group's count is NULL (coded): a residual
    never undoes a suppression. Stops on a negative residual. Returns the frame
    and the rows added.
    """
    races = frame.filter(
        (pl.col(MOTHER_AGE_COL) == "all")
        & pl.col("demographic").is_in(["all", *rt.KNOWN_RACE_GROUPS])
    )
    n_parts = 1 + len(rt.KNOWN_RACE_GROUPS)
    resid = races.group_by(list(keys)).agg(
        [
            pl.when(pl.col(c).is_null().any() | (pl.len() != n_parts))
            .then(None)
            .otherwise(
                pl.col(c).filter(pl.col("demographic") == "all").sum()
                - pl.col(c).filter(pl.col("demographic") != "all").sum()
            )
            .alias(c)
            for c in count_cols
        ]
    )
    negative = resid.filter(pl.any_horizontal([pl.col(c) < 0 for c in count_cols]))
    if negative.height:
        raise ValueError(f"race groups exceed the total: {negative.head(5)}")
    rest = [
        c
        for c in frame.columns
        if c not in (*keys, *count_cols, "demographic", MOTHER_AGE_COL)
    ]
    resid = resid.with_columns(
        pl.lit(rt.RACE_UNKNOWN).alias("demographic"),
        pl.lit("all").alias(MOTHER_AGE_COL),
        *[pl.lit(None, dtype=frame.schema[c]).alias(c) for c in rest],
    )
    return pl.concat([frame, resid.select(frame.columns)], how="vertical"), resid.height


def check_mother_ages_add_up(
    frame: pl.DataFrame, count_cols: Sequence[str], where: str
) -> int:
    """Stop unless the mother's age groups add up to ``all`` on each count
    column (rows where every part is published). Returns places checked."""
    ages = frame.filter(pl.col("demographic") == "all")
    for col in count_cols:
        sums = ages.group_by(GEO).agg(
            total=pl.col(col).filter(pl.col(MOTHER_AGE_COL) == "all").first(),
            parts=pl.col(col).filter(pl.col(MOTHER_AGE_COL) != "all").sum(),
            nulls=pl.col(col).filter(pl.col(MOTHER_AGE_COL) != "all").null_count(),
            n=(pl.col(MOTHER_AGE_COL) != "all").sum(),
        )
        bad = sums.filter(
            (pl.col("n") != len(AGE_GROUPS))
            | ((pl.col("nulls") == 0) & (pl.col("total") != pl.col("parts")))
        )
        if bad.height:
            raise ValueError(
                f"{where}: mother's age groups do not add to all ({col}): {bad.head(5)}"
            )
    return ages.select(GEO).n_unique()


def build_one_way_year(
    year: int,
    measures: Mapping[str, str],
    count_cols: Sequence[str],
    manifest: TransformManifest,
    checks: dict[str, int],
    rules=None,
    *,
    source: Source = BIRTHS_SOURCE,
    counts: BirthYearCounts | None = None,
    check_response: ResponseCheck | None = None,
) -> tuple[pl.DataFrame, BirthYearCounts]:
    """One year's rows: the ``none`` totals, the race groups and the mother's
    age groups, never crossed, plus ``race_unknown``.

    Columns: ``Geography``, ``demographic``, ``mother_age``, and per measure
    its value and ``__code``. The race x ethnicity ``All x All`` row and the
    ``All Mothers Reproductive`` row must equal the ``none`` row on every
    measure; they are then dropped (``none``'s copy is kept). ``source``,
    ``check_response``: as :func:`read_breakdown`; ``counts``: a topic's own
    (sub)class instance to fill (a fresh :class:`BirthYearCounts` by default).
    """
    counts = counts if counts is not None else BirthYearCounts()
    if rules is None:
        rules = rt.page_rules(source.bronze_dir, source.module)
    values = list(measures.values())
    cols = [GEO, "demographic", MOTHER_AGE_COL] + [
        n for c in values for n in (c, c + CODE)
    ]
    where = f"{source.module} {year}"

    def read(bd: str) -> pl.DataFrame:
        return read_breakdown(
            year,
            bd,
            measures,
            count_cols,
            checks,
            counts,
            rules,
            source=source,
            check_response=check_response,
        )

    none = read("none").with_columns(
        pl.lit("all").alias("demographic"), pl.lit("all").alias(MOTHER_AGE_COL)
    )
    race_eth = read("race-eth")
    counts.unknown_race_births = int(
        race_eth.filter(
            (pl.col(GEO) == rt.STATE)
            & (pl.col("Race") == "Unknown")
            & (pl.col("Ethnicity") == LIST_TOTALS["Ethnicity"][0])
        )[count_cols[0]].item()
    )
    races = rt.race_eth_rows(race_eth).with_columns(pl.lit("all").alias(MOTHER_AGE_COL))
    counts.unused_race_eth_rows = race_eth.height - races.height
    _record_demographic_slice(manifest)
    ages = mother_age_rows(read("mage"), manifest).with_columns(
        pl.lit("all").alias("demographic")
    )
    for name, rows in (
        ("race_eth_all_equals_none", races),
        ("mother_age_all_equals_none", ages),
    ):
        dup = rows.filter(
            (pl.col("demographic") == "all") & (pl.col(MOTHER_AGE_COL) == "all")
        )
        _add_check(
            checks,
            name,
            require_equal(
                dup.select([GEO, *values]),
                none.select([GEO, *values]),
                [GEO],
                values,
                name,
                where,
            ),
        )
        counts.duplicate_total_rows += dup.height
    frame = pl.concat(
        [
            none.select(cols),
            races.filter(pl.col("demographic") != "all").select(cols),
            ages.filter(pl.col(MOTHER_AGE_COL) != "all").select(cols),
        ],
        how="vertical",
    )
    _add_check(
        checks,
        "mother_ages_add_to_all",
        check_mother_ages_add_up(frame, count_cols, where),
    )
    frame, counts.race_unknown_rows = add_race_unknown(frame, count_cols)
    return frame, counts


# =============================================================================
# Populations (OASIS population module)
# =============================================================================


def read_female_population(year: int, checks: dict[str, int]) -> pl.DataFrame:
    """Females per place by :data:`FEMALE_BANDS` band: ``Geography`` plus one
    ``females_<band>`` column each (Int64). From the population module's
    age-sex response (female rows, summary rows dropped; never coded)."""
    rules = rt.page_rules(rt.POPULATION_DIR, rt.POPULATION_MODULE)
    (path,) = rt.response_files(
        rt.POPULATION_DIR, rt.POPULATION_MODULE, year, "age-sex", None
    )
    frame, _ = rt.decode_file(path, rules, {rt.POPULATION_MEASURE: "pop"}, year=year)
    female = frame.filter(~pl.col("is_summary") & (pl.col("Sex") == "Female"))
    if female["pop" + CODE].is_not_null().any():
        raise ValueError(f"{path.name}: coded population cells")
    ages = set(female["Age"].unique())
    needed = {a for band in FEMALE_BANDS.values() for a in band}
    if needed - ages:
        raise ValueError(f"{path.name}: population age rows missing {needed - ages}")
    out = female.group_by(GEO).agg(
        [
            pl.col("pop")
            .filter(pl.col("Age").is_in(list(band)))
            .sum()
            .alias(f"females_{name}")
            for name, band in FEMALE_BANDS.items()
        ]
    )
    _add_check(checks, "female_population_places_read", out.height)
    return out.with_columns(pl.exclude(GEO).cast(pl.Int64))


def read_group_population(year: int, checks: dict[str, int]) -> pl.DataFrame:
    """Each place's residents per platform group (``all`` and the seven race
    groups; all ages, both sexes): ``Geography``, ``demographic``,
    ``group_population``. The rate helper's reader, which checks that the
    race groups add to the total."""
    pop, _ = rt.read_population(year, checks)
    return pop.filter(
        pl.col("demographic").is_in(["all", *rt.KNOWN_RACE_GROUPS])
    ).rename({rt.POPULATION_COL: "group_population"})


def check_age_groups_have_females(fem: pl.DataFrame, where: str) -> None:
    """Every place has females in every mother's age group (so the
    no-residents masks never apply to those rows); stop otherwise."""
    cols = [f"females_{b}" for b in EXACT_BANDS] + ["females_45_54"]
    empty = fem.filter(pl.any_horizontal([pl.col(c) <= 0 for c in cols]))
    if empty.height:
        raise ValueError(
            f"{where}: a mother's age group with no females: {empty.head(5)}"
        )


def read_group_population_10_59(year: int, checks: dict[str, int]) -> pl.DataFrame:
    """Each place's residents aged 10-59 (both sexes) per platform group
    (``all`` and the seven race groups): ``Geography``, ``demographic``,
    :data:`POP_10_59`. From the population module's ``age-race-eth`` response
    (summary rows dropped; never coded; the age rows must be there). ``null``
    cells are zero, so a group with nobody of those ages sums to 0."""
    rules = rt.page_rules(rt.POPULATION_DIR, rt.POPULATION_MODULE)
    (path,) = rt.response_files(
        rt.POPULATION_DIR, rt.POPULATION_MODULE, year, "age-race-eth", None
    )
    frame, _ = rt.decode_file(path, rules, {rt.POPULATION_MEASURE: "pop"}, year=year)
    if frame["pop" + CODE].is_not_null().any():
        raise ValueError(f"{path.name}: coded population cells")
    body = frame.filter(~pl.col("is_summary"))
    missing = set(AGES_10_59) - set(body["Age"].unique())
    if missing:
        raise ValueError(f"{path.name}: population age rows missing {missing}")
    groups = rt.race_eth_rows(
        body.filter(pl.col("Age").is_in(AGES_10_59)).drop("is_summary", "pop" + CODE)
    )
    out = groups.group_by(GEO, "demographic").agg(
        pl.col("pop").fill_null(0).sum().cast(pl.Int64).alias(POP_10_59)
    )
    _add_check(checks, "population_10_59_cells_read", out.height)
    return out


# =============================================================================
# No rate on no residents (the rate topics' decision 7, for births)
# =============================================================================


def mask_no_residents(
    frame: pl.DataFrame,
    count_col: str,
    rate_cols: Sequence[str],
    pop_col: str,
    where: str,
) -> tuple[pl.DataFrame, dict[str, int], int]:
    """NULL every rate wherever ``pop_col`` is 0 (the group has no residents).

    OASIS shows such a group's rates as 0 (its ``null``); a rate on no
    population is undefined and would rank lowest. The count stays as
    published. Stops, masking nothing, if such a row carries a published rate
    other than 0, or a published rate beside births. Rows with births and no
    residents, whose rates OASIS codes itself (``-2``), are counted, not
    masked. Rows without ``pop_col`` (NULL) are untouched. Returns the frame,
    the cells NULLed per rate column, and the rows with births.
    """
    no_pop = pl.col(pop_col).fill_null(-1) == 0
    published = pl.any_horizontal([pl.col(c).is_not_null() for c in rate_cols])
    zero_display = (pl.col(count_col) == 0) & pl.all_horizontal(
        [pl.col(c).is_null() | (pl.col(c) == 0) for c in rate_cols]
    )
    unexpected = frame.filter(no_pop & published & ~zero_display.fill_null(False))
    if unexpected.height:
        raise ValueError(
            f"{where}: {unexpected.height} rows with no residents carry a published "
            f"rate beside births or a rate other than 0: {unexpected.head(5)}"
        )
    masked = {
        c: int(frame.select((no_pop & pl.col(c).is_not_null()).sum()).item() or 0)
        for c in rate_cols
    }
    with_births = int(
        frame.select((no_pop & (pl.col(count_col) > 0)).sum()).item() or 0
    )
    frame = frame.with_columns(
        [pl.when(no_pop).then(None).otherwise(pl.col(c)).alias(c) for c in rate_cols]
    )
    return frame, masked, with_births


def record_no_residents_mask(
    manifest: TransformManifest, year: int, masked: Mapping[str, int], with_births: int
) -> None:
    """One masked-value event per rate column and year, and the births note."""
    for col, n in masked.items():
        manifest.record_masked(col, n, NO_RESIDENTS_REASON, years=[year])
    if with_births:
        manifest.notes.setdefault(NO_RESIDENTS_EVENTS_NOTE, {})[str(year)] = with_births


def mask_no_residents_10_59(
    frame: pl.DataFrame, count_col: str, rate_cols: Sequence[str], where: str
) -> tuple[pl.DataFrame, dict[str, int], int]:
    """NULL every rate wherever the group has residents but nobody aged 10-59
    (:data:`POP_10_59` 0; NULL, as on ``race_unknown``, is untouched), so no
    females of the rate's ages: OASIS's 0 there is undefined.

    Stops, masking nothing, if such a row carries a published rate other
    than 0 or a published rate beside an event. Rows with events and nobody
    of those ages, whose rate OASIS codes itself, are counted, not masked.
    Returns the frame, the cells NULLed per rate column and the rows with
    events. A group with residents of those ages but no females 10-55 keeps
    OASIS's 0: the population module has no female population by race."""
    no_ages = pl.col(POP_10_59).fill_null(-1) == 0
    for col in rate_cols:
        unexpected = frame.filter(
            no_ages
            & pl.col(col).is_not_null()
            & ((pl.col(col) != 0) | (pl.col(count_col) != 0))
        )
        if unexpected.height:
            raise ValueError(
                f"{where}: {unexpected.height} rows with nobody aged 10-59 carry a "
                f"published {col} beside events or other than 0: "
                f"{unexpected.head(5)}"
            )
    masked = {
        c: int(frame.select((no_ages & pl.col(c).is_not_null()).sum()).item() or 0)
        for c in rate_cols
    }
    with_events = int(
        frame.select((no_ages & (pl.col(count_col) > 0)).sum()).item() or 0
    )
    frame = frame.with_columns(
        [pl.when(no_ages).then(None).otherwise(pl.col(c)).alias(c) for c in rate_cols]
    )
    return frame, masked, with_events


def record_no_ages_mask(
    manifest: TransformManifest,
    year: int,
    masked: Mapping[str, int],
    with_events: int,
    events_note: str,
) -> None:
    """One masked-value event per rate column and year (:data:`NO_AGES_REASON`)
    and the rows with events on ``events_note``."""
    for col, n in masked.items():
        manifest.record_masked(col, n, NO_AGES_REASON, years=[year])
    if with_events:
        manifest.notes.setdefault(events_note, {})[str(year)] = with_events


def no_residents_masked(
    manifest: TransformManifest, rate_cols: Sequence[str]
) -> dict[str, int]:
    """Cells NULLed by :func:`mask_no_residents` per rate column (manifest)."""
    out = dict.fromkeys(rate_cols, 0)
    for event in manifest.masked_values:
        if event["reason"] == NO_RESIDENTS_REASON and event["column"] in out:
            out[event["column"]] += int(event["count"])
    return out


# =============================================================================
# Cell codes
# =============================================================================


class CodeTally:
    """OASIS cell codes per column: per year (manifest ``source_nulls``) and
    in total (``code_totals``, worded into ``null_meaning``)."""

    def __init__(self, cols: Sequence[str]) -> None:
        self.cols = list(cols)
        self.by_year: dict[str, dict[str, dict[str, int]]] = {c: {} for c in self.cols}
        self.totals: dict[str, dict[str, int]] = {c: {} for c in self.cols}

    def add(self, frame: pl.DataFrame) -> None:
        for col, per_year in rt.code_counts_by_year(frame, self.cols).items():
            self.by_year[col].update(per_year)
        for col, codes in rt.code_counts(frame, self.cols).items():
            for code, n in codes.items():
                self.totals[col][code] = self.totals[col].get(code, 0) + n

    def record(self, manifest: TransformManifest) -> dict[str, dict[str, int]]:
        manifest.add_note("source_nulls", self.by_year)
        codes = {
            c: dict(sorted(v.items(), key=lambda kv: int(kv[0])))
            for c, v in self.totals.items()
        }
        manifest.add_note("code_totals", codes)
        return codes


# =============================================================================
# Manifest accounting, finishing and export
# =============================================================================


def record_year(
    manifest: TransformManifest,
    year: int,
    counts: BirthYearCounts,
    measures: Sequence[str],
    skipped: int,
    extra_filtered: Sequence[tuple[int, str]] = (),
) -> None:
    """Row accounting: decoded rows in, every row not carried to gold named.
    ``extra_filtered``: a topic's own (rows, reason) events (the pregnancies'
    unknown county)."""
    manifest.record_bronze(year, counts.bronze_rows)
    for name, breakdown, rows in counts.files:
        manifest.record_file(Path(name), year, breakdown, rows, list(measures))
    manifest.record_filtered(
        year, counts.summary_rows, "oasis_summary_rows_cross_check_only"
    )
    manifest.record_filtered(
        year,
        counts.unused_race_eth_rows,
        "oasis_race_eth_cells_not_a_platform_group (race-only groups including "
        "Hispanic mothers, ethnicity-only and unknown cells; the unknown cells "
        "are counted in race_unknown)",
    )
    manifest.record_filtered(
        year,
        counts.duplicate_total_rows,
        "race_eth_and_mother_age_all_rows_duplicate_the_none_request (cross-checked)",
    )
    for rows, reason in extra_filtered:
        manifest.record_filtered(year, rows, reason)
    manifest.record_filtered(year, skipped, "not_georgia_or_a_county")
    manifest.notes.setdefault("derived_rows", {})[str(year)] = {
        rt.RACE_UNKNOWN: counts.race_unknown_rows
    }


@dataclass(frozen=True)
class Layout:
    """A births topic's gold layout (``detail_level`` last; export drops it)."""

    natural_keys: tuple[str, ...]
    metric_columns: tuple[str, ...]
    target_types: Mapping[str, pl.DataType]
    sort_col: str

    @property
    def standard_columns(self) -> list[str]:
        return [*self.natural_keys, *self.metric_columns, "detail_level"]

    @property
    def dedup_keys(self) -> dict[str, list[str]]:
        rest = [k for k in self.natural_keys if k not in ("county_fips", "tract_geoid")]
        return {"state": rest, "county": ["county_fips", *rest]}


def finish_year(frame: pl.DataFrame, layout: Layout) -> pl.DataFrame:
    """One year's rows as gold: harmonize, collision guard, dedup (a no-op by
    construction; the published count wins were a key ever repeated) and
    geography nulling."""
    columns = layout.standard_columns
    (frame,) = harmonize_columns(
        [frame.select(columns)], columns, dict(layout.target_types)
    )
    assert_no_natural_key_collisions(
        frame,
        natural_keys=list(layout.natural_keys),
        metric_cols=list(layout.metric_columns),
    )
    frame = deduplicate_by_levels(frame, layout.dedup_keys, sort_col=layout.sort_col)
    return null_aggregate_geography(
        frame,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )


def export_by_year(
    gold: pl.DataFrame, gold_dir: Path, layout: Layout, years: Sequence[int]
) -> None:
    """``export_to_parquet`` one year at a time (a year's memory, same bytes)."""
    for year in years:
        export_to_parquet(
            gold.filter(pl.col("year") == year),
            gold_dir,
            layout.standard_columns,
            detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
        )
        gc.collect()


# =============================================================================
# Pins
# =============================================================================


def assert_pins(
    gold: pl.DataFrame, pins: Sequence[dict], rate_cols: Sequence[str]
) -> None:
    """Stop unless each pinned row has its documented values.

    A pin is ``{"county_fips": ... | None, "year", "demographic"?,
    "mother_age"?, <col>: value, ...}`` (``demographic`` and ``mother_age``
    default to ``all``); rates compare rounded to 0.1, counts exactly.
    """
    for pin in pins:
        keys = {"demographic": "all", MOTHER_AGE_COL: "all"} | {
            k: v for k, v in pin.items() if k in ("year", "demographic", MOTHER_AGE_COL)
        }
        cond = pl.lit(True)
        for k, v in keys.items():
            cond = cond & (pl.col(k) == v)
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
        for col, want in pin.items():
            if col in keys or col == "county_fips":
                continue
            got = row[col]
            if col in rate_cols and got is not None:
                got = round(got, 1)
            if got != want:
                raise ValueError(f"pin {pin}: {col} is {got}, documented {want}")


def state_pin(
    year: int, demographic: str = "all", mother_age: str = "all", **values
) -> dict:
    """A pin on Georgia's row."""
    return {
        "county_fips": None,
        "year": year,
        "demographic": demographic,
        MOTHER_AGE_COL: mother_age,
        **values,
    }


# The 2007-2008 race recording break, Georgia births (the same births in
# every births topic carrying num_births): multiracial births jump, white and
# native_american fall, and births of unknown race appear 2008-2016.
RACE_BREAK_BIRTHS: dict[str, dict[int, int]] = {
    "multiracial": {2006: 648, 2007: 3_538, 2008: 6_961},
    "white": {2007: 66_940, 2008: 57_568},
    "native_american": {2007: 215, 2008: 91},
}
UNKNOWN_RACE_YEARS = (2008, 2016)  # births of unknown race (non-Hispanic) exist
RACE_SETTLED_FROM = 2010  # Georgia's race groups are comparable from here
# Counties break harder and later (data-review-claude Fix 1): through 2012
# many county-years have most births of unknown race or ethnicity, and a few
# counties' Hispanic births spike in 2008-2009. Comparable from here.
RACE_COUNTY_SETTLED_FROM = 2013
UNKNOWN_SHARE_FLAG = 0.25  # race_unknown share of births the prose counts
# The births topic's race mask (decision 3: race_unknown over 20% of a
# place-year's births) covers this many county-years, 2000-2012; the topics
# that mask by the same births share (infant and fetal deaths' births half)
# stop unless theirs is the same count.
RACE_MASK_PLACE_YEARS = 97
# The counties with the most such years (FIPS -> name), the Tennessee border.
BORDER_COUNTIES = {"13047": "Catoosa", "13083": "Dade", "13295": "Walker"}
TIFT, SUMTER, WALTON, MACON = "13277", "13261", "13297", "13193"
# County figures the prose quotes, pinned: (county, group) -> {year: births}.
RACE_BREAK_COUNTY_BIRTHS: dict[tuple[str, str], dict[int, int]] = {
    (TIFT, "black"): {2011: 16, 2015: 199},
    (TIFT, rt.RACE_UNKNOWN): {2011: 414},
    (SUMTER, "hispanic"): {2007: 92, 2008: 336, 2009: 290, 2010: 56},
    (WALTON, "hispanic"): {2007: 92, 2008: 361, 2009: 368},
    (MACON, "hispanic"): {2007: 17, 2008: 72},
}
# Their 2008 Hispanic general fertility rates (a rate topic pins them).
HISPANIC_SPIKE_GFR = {SUMTER: 954.5, MACON: 960.0}
RACE_BREAK_PINS: list[dict] = [
    state_pin(year, group, **{BIRTHS_COL: n})
    for group, series in RACE_BREAK_BIRTHS.items()
    for year, n in series.items()
] + [
    {
        "county_fips": fips,
        "year": year,
        "demographic": group,
        MOTHER_AGE_COL: "all",
        BIRTHS_COL: n,
    }
    for (fips, group), series in RACE_BREAK_COUNTY_BIRTHS.items()
    for year, n in series.items()
]


def race_break_facts(gold: pl.DataFrame) -> dict:
    """Data-derived figures of the race break prose: Georgia's race_unknown
    births and share by year, and the multiracial births' range once settled
    (from :data:`RACE_SETTLED_FROM`)."""
    state = gold.filter(
        pl.col("county_fips").is_null() & (pl.col(MOTHER_AGE_COL) == "all")
    )
    wide = state.pivot(on="demographic", index="year", values=BIRTHS_COL).sort("year")
    share = wide.with_columns(share=pl.col(rt.RACE_UNKNOWN) / pl.col("all")).select(
        "year", rt.RACE_UNKNOWN, "share"
    )
    peak = share.sort("share").row(-1, named=True)
    settled = wide.filter(pl.col("year") >= RACE_SETTLED_FROM)["multiracial"]
    return {
        **_county_race_break_facts(gold),
        "multiracial_settled_min": int(settled.min()),
        "multiracial_settled_max": int(settled.max()),
        "race_unknown_by_year": dict(share.select("year", rt.RACE_UNKNOWN).iter_rows()),
        "race_unknown_share_max": float(peak["share"]),
        "race_unknown_share_max_year": int(peak["year"]),
        "race_unknown_share_newest": float(share.row(-1, named=True)["share"]),
        "newest_year": int(share.row(-1, named=True)["year"]),
    }


def _county_race_break_facts(gold: pl.DataFrame) -> dict:
    """County-years whose births are more than :data:`UNKNOWN_SHARE_FLAG`
    race_unknown: how many, their span and the highest share. Stops unless
    none is from :data:`RACE_COUNTY_SETTLED_FROM` on and the counties with the
    most are :data:`BORDER_COUNTIES` (the prose says both)."""
    counties = gold.filter(
        pl.col("county_fips").is_not_null() & (pl.col(MOTHER_AGE_COL) == "all")
    )
    wide = counties.pivot(
        on="demographic", index=["year", "county_fips"], values=BIRTHS_COL
    ).with_columns(share=pl.col(rt.RACE_UNKNOWN) / pl.col("all"))
    flagged = wide.filter(pl.col("share") > UNKNOWN_SHARE_FLAG)
    late = flagged.filter(pl.col("year") >= RACE_COUNTY_SETTLED_FROM)
    # RACE_MASKED_NOTE says these county-years are among the race mask's:
    # true while the flag is at least the mask's threshold on the same share.
    if UNKNOWN_SHARE_FLAG < rt.UNKNOWN_RACE_SHARE_MAX:
        raise ValueError("UNKNOWN_SHARE_FLAG is below the race mask's threshold")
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
    return {
        "county_unknown_flagged": flagged.height,
        "county_unknown_counties": flagged["county_fips"].n_unique(),
        "county_unknown_first_year": int(flagged["year"].min()),
        "county_unknown_last_year": int(flagged["year"].max()),
        "county_unknown_share_max": float(flagged["share"].max()),
        "county_unknown_share_max_settled": float(
            wide.filter(pl.col("year") >= RACE_COUNTY_SETTLED_FROM)["share"].max()
        ),
    }


def check_unknown_race_years(by_year: Mapping[int, int]) -> None:
    """Stop unless Georgia's births of unknown race (OASIS's ``Unknown`` race,
    every ethnicity; :attr:`BirthYearCounts.unknown_race_births`) are above 0
    exactly in :data:`UNKNOWN_RACE_YEARS`, the span the race break prose
    names."""
    lo, hi = UNKNOWN_RACE_YEARS
    wrong = {y: n for y, n in by_year.items() if (n > 0) != (lo <= y <= hi)}
    if wrong:
        raise ValueError(
            f"births of unknown race outside / missing in {lo}-{hi}: {wrong}; "
            "update UNKNOWN_RACE_YEARS and the prose."
        )


# The bridge from the county race break to the race mask (the births
# topic's sentence, every caller's default since the 2026-10-30 round-2
# reviews): the county figures the prose quotes are OASIS's, and the race
# mask NULLs those county-years' race groups here (every county-year above
# UNKNOWN_SHARE_FLAG is above the mask's 20%).
RACE_MASKED_NOTE = (
    " Those county-years, and the others with more than 20% of births of "
    "unknown race, have their race groups NULL here (our mask), Tift's 2011 "
    "black births among them."
)


def race_break_prose(
    f: dict,
    *,
    top: Mapping | None = None,
    rate_col: str = "",
    masked_note: str | None = None,
) -> str:
    """The race recording break, quoted from the pins and ``race_break_facts``.

    ``top`` (optional): the highest multiracial rate row, quoted with
    ``rate_col`` when the topic carries a rate. ``masked_note``: the sentence
    appended after the county prose; default :data:`RACE_MASKED_NOTE` (every
    births topic masks race groups where race is mostly unknown), ``""`` for
    none."""
    if masked_note is None:
        masked_note = RACE_MASKED_NOTE
    multi, white, native = (
        RACE_BREAK_BIRTHS[g] for g in ("multiracial", "white", "native_american")
    )
    lo, hi = UNKNOWN_RACE_YEARS
    extreme = ""
    if top is not None:
        extreme = (
            f" (the highest rate here, {top[rate_col]:,.0f} per 1,000, is "
            f"{top['demographic']} births in county {top['county_fips']} in "
            f"{top['year']})"
        )
    return (
        "The race groups' series break in 2007-2008, which looks like a change in "
        "how the mother's race was recorded (our reading; OASIS documents none): "
        f"multiracial births rose from {multi[2006]:,} in 2006 to {multi[2007]:,} in "
        f"2007 and {multi[2008]:,} in 2008, then held between "
        f"{f['multiracial_settled_min']:,} and {f['multiracial_settled_max']:,} a "
        f"year from {RACE_SETTLED_FROM}, so multiracial figures of 2007-2009 are "
        f"not comparable with other years{extreme}; white births fell from "
        f"{white[2007]:,} to "
        f"{white[2008]:,} and native_american births from {native[2007]:,} to "
        f"{native[2008]:,} in 2008. race_unknown (unknown ethnicity, and in "
        f"{lo}-{hi} also births recorded with no race) peaks at "
        f"{f['race_unknown_share_max']:.1%} of Georgia's births in "
        f"{f['race_unknown_share_max_year']} ({f['race_unknown_share_newest']:.1%} "
        f"in {f['newest_year']}), so the race groups run that much low. "
        f"{_county_race_break_prose(f, rates=top is not None)}{masked_note}"
    )


def _county_race_break_prose(f: dict, *, rates: bool) -> str:
    """Counties break harder and later than Georgia (data-review-claude Fix
    1), quoted from :data:`RACE_BREAK_COUNTY_BIRTHS` (OASIS's figures, pinned
    before the race mask, which NULLs Tift's 2011 race groups: said as
    OASIS's, the round-2 reviews) and the facts. ``rates``:
    the topic carries the fertility rate (its pins hold Sumter's and Macon's
    2008 Hispanic rates, :data:`HISPANIC_SPIKE_GFR`)."""
    tift_black = RACE_BREAK_COUNTY_BIRTHS[(TIFT, "black")]
    tift_unknown = RACE_BREAK_COUNTY_BIRTHS[(TIFT, rt.RACE_UNKNOWN)][2011]
    sumter = RACE_BREAK_COUNTY_BIRTHS[(SUMTER, "hispanic")]
    border = ", ".join(list(BORDER_COUNTIES.values())[:-1])
    border += f" and {list(BORDER_COUNTIES.values())[-1]}"
    return (
        "Counties break harder and for longer: in "
        f"{f['county_unknown_flagged']} county-years of "
        f"{f['county_unknown_first_year']}-{f['county_unknown_last_year']} (none "
        f"since; {f['county_unknown_counties']} counties) more than "
        f"{UNKNOWN_SHARE_FLAG:.0%} of births have no recorded race or ethnicity, "
        f"up to {f['county_unknown_share_max']:.0%}, most often in {border} "
        "(the Tennessee border) and in Tift and nearby counties from 2007, so "
        "OASIS's race groups for those county-years run far low (Tift: "
        f"{tift_unknown} of its births in 2011 had no recorded race or "
        f"ethnicity, and OASIS counts its black births as {tift_black[2011]} in "
        f"2011 and {tift_black[2015]} in 2015). Hispanic births spiked in "
        f"Sumter, Walton and Macon in 2008-2009 (Sumter: {sumter[2007]}, "
        f"{sumter[2008]}, "
        f"{sumter[2009]} and {sumter[2010]} in 2007-2010)"
        + (
            ", so Sumter's and Macon's Hispanic fertility rates of 2008 are "
            f"{HISPANIC_SPIKE_GFR[SUMTER]:,.1f} and {HISPANIC_SPIKE_GFR[MACON]:,.1f} "
            "per 1,000"
            if rates
            else ""
        )
        + ". Compare a county's race groups over time from "
        f"{RACE_COUNTY_SETTLED_FROM} only (its race_unknown share has been at most "
        f"{f['county_unknown_share_max_settled']:.0%} since)."
    )


# =============================================================================
# Shared prose
# =============================================================================

SCOPE_SENTENCE = (
    "Live births to mothers who live in Georgia, placed by the mother's county "
    "of residence (not where the birth happened); OASIS counts births, not "
    "pregnancies, so twins are two births."
)
RACE_SENTENCE = (
    "Race groups are the mother's race and ethnicity in the platform "
    "convention: hispanic is Hispanic of any race; white, black, asian, "
    "native_american (American Indian or Alaska Native), pacific_islander "
    "(Native Hawaiian or Other Pacific Islander) and multiracial are "
    "non-Hispanic. race_unknown is our calculation, the total minus those "
    "seven (unknown ethnicity, or non-Hispanic of unknown race), so the race "
    "groups add up to all where every group's count is published (our race "
    "mask NULLs them in the place-years where race is mostly unknown); "
    "it has no rate."
)
MOTHER_AGE_SENTENCE = (
    "mother_age is the mother's age at the birth in OASIS's groups (10_14, "
    "15_17, 18_19, then five-year groups to 40_44, and 45_55); the groups add "
    "up to all. OASIS splits the teen years into 15_17 and 18_19 and publishes "
    "no 15-19 rate."
)
ONE_WAY_SENTENCE = (
    "demographic and mother_age are never crossed: a race group's row has "
    "mother_age = 'all', and a mother's age row has demographic = 'all'."
)
SUPPRESSION_SENTENCE = (
    "OASIS publishes every birth count, however small, and withholds rates on "
    "1-4 births (NULL here); the platform adds no suppression of its own and "
    "never recomputes a withheld rate."
)
NOT_SERVED_SENTENCE = (
    "Not served here: OASIS's SES-vulnerability and payer rows (their rates "
    "divide every group's births by the whole place's females 10-55, so they "
    "are not rates of the group) and the mother's education."
)


# =============================================================================
# Shared quality checks (the 2026-10-30 round-2 reviews)
# =============================================================================


def masked_place_years_sql(masked: Sequence[Sequence]) -> str:
    """The place-years ``masked`` ((year, county FIPS) pairs) as a SQL table
    ``m(y, c)``, for a converse check where the race mask's share cannot be
    read back from gold (its inputs are the masked cells themselves); the
    YPLL topics' pattern."""
    if not masked:
        return "(SELECT NULL::INTEGER AS y, NULL::VARCHAR AS c WHERE FALSE) m"
    rows = ", ".join(
        f"({int(y)}, {'NULL' if c is None else repr(str(c))})" for y, c in masked
    )
    return f"(VALUES {rows}) m(y, c)"


def race_counties_bounded_check(
    count: str,
    *,
    name: str,
    description: str,
    grain: Sequence[str] = (),
    where: str = "TRUE",
    cap: str | None = None,
    num_counties: int = 159,
) -> dict:
    """Keeps a race group's county sums tested where the race mask NULLs some
    counties (the add-up checks skip those sums): per race group, year and
    ``grain``, Georgia's ``count`` minus the counties' published ones lies
    between 0 and the masked counties' ``cap``, so it is exactly 0 where no
    county is masked; every county row present and Georgia's published.
    ``cap``: an SQL aggregate over a county's rows of the same year and
    ``grain`` bounding any one race group's count there (default: all minus
    race_unknown, the known-race ``count``); ``where``: the rows in scope."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    cap = cap or (
        f"MAX(CASE WHEN demographic = 'all' THEN {count} END) - "
        f"MAX(CASE WHEN demographic = '{rt.RACE_UNKNOWN}' THEN {count} END)"
    )
    src = f"(SELECT * FROM {{object}} WHERE {where})"
    keys = ", ".join(f"f.{k}" for k in ("year", "demographic", *grain))
    place = ", ".join(("year", "county_fips", *grain))
    join = " AND ".join(f"f.{k} = k.{k}" for k in ("year", "county_fips", *grain))
    county = "f.county_fips IS NOT NULL"
    hidden = f"{county} AND f.{count} IS NULL"
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {keys}, "
            f"SUM(CASE WHEN f.county_fips IS NULL THEN f.{count} END) AS state, "
            f"COALESCE(SUM(CASE WHEN {county} THEN f.{count} END), 0) AS shown, "
            f"COALESCE(SUM(CASE WHEN {hidden} THEN k.cap END), 0) AS hidden, "
            f"COUNT(CASE WHEN {hidden} AND k.cap IS NULL THEN 1 END) AS open, "
            f"COUNT(CASE WHEN {county} THEN 1 END) AS n "
            f"FROM {src} f LEFT JOIN (SELECT {place}, {cap} AS cap FROM {src} "
            f"WHERE county_fips IS NOT NULL GROUP BY {place}) k ON {join} "
            f"WHERE f.demographic IN ({groups}) GROUP BY {keys}) "
            f"WHERE state IS NULL OR open > 0 OR n <> {num_counties} OR "
            "state - shown < 0 OR state - shown > hidden"
        ),
        "mustBe": 0,
    }

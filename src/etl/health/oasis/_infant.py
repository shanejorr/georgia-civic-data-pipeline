"""Shared logic for OASIS infant-death topics: age at death, the infant cause
tree and the live-births denominator.

OASIS has two infant mortality modules: by year of death (``infantmortality``,
the period topic ``health/oasis/infant_deaths``, built 2026-10-29) and by
year of birth (``infantmortcohort``, the optional
``infant_deaths_birth_cohort``). Both publish the same five death counts and
their rates (infant, early neonatal, late neonatal, neonatal, postneonatal;
the cohort module prefixes each measure with ``PPOR - ``), the same cause list
(``config/data/causesInfantDeath.json``, byte for byte the same file), and
every rate divides by live births, which OASIS's births module (``dtt_birth``)
publishes. ``fetal_deaths`` (fetal deaths per 1,000 live births plus fetal
deaths) can share the births reader.

Decisions implemented here (each checked where it is used, the run stopping
otherwise):

1. **Age at death is a categorical** (``age_at_death``), not five metric
   pairs: ``all`` (every infant death, under 1 year), ``neonatal`` (0-27
   days), ``early_neonatal`` (0-6 days), ``late_neonatal`` (7-27 days) and
   ``postneonatal`` (28-364 days), OASIS's periods (DefInfantDeath.html). All
   five are the same event (an infant death), so one measure family; their
   rates share the live-births denominator. :func:`check_age_identities`
   stops unless ``all = neonatal + postneonatal`` and ``neonatal =
   early_neonatal + late_neonatal`` on every decoded row (summary rows
   included). ``neonatal`` is kept although it is early + late: it is a
   standard published measure, and OASIS publishes its rate where the parts'
   rates are withheld (1-4 deaths each, 5 or more together), so the column is
   ``non_additive``.
2. **The cause tree** (:func:`infant_causes`) nests like OASIS Detailed:
   four groups (``Fetal and Infant Conditions``, ``Birth Defects``, ``SIDS``,
   ``External Causes``), each followed by the causes listed in it; ``All
   Causes`` is every infant death. OASIS's ``Selected Causes Total`` is the sum
   of the selected *listed* causes, groups and total left out
   (DefInfantDeath.html: it "refers only to any subcategories of a given
   parent cause category"); every response of the period module carries it
   when several causes are selected (checked by the topic).
3. **Births** (:func:`read_births`) are the births module's ``Births`` for the
   same year, place and group: ``all`` from its ``none`` request and the seven
   platform race groups from its race x ethnicity request (by the mother's
   race and ethnicity). A birth count is never coded, NULL or fractional;
   ``County Summary`` equals ``Georgia``; the race x ethnicity identities hold;
   the race x ethnicity ``All x All`` row equals ``none``.
4. **Rates are deaths / births x 1,000** (:func:`check_rates`): every
   published rate of a row whose births are known is reproduced exactly (to
   1e-9; OASIS's JSON carries unrounded rates).
5. **No rate on no births** (:func:`mask_no_births`), the analogue of the rate
   topics' no-population mask: OASIS writes ``null`` (zero) for every measure
   of a group with no births in a place, so it shows a rate of 0; a rate per
   1,000 births with no births is undefined and would rank lowest, so the
   rate is NULL there (our mask, counted on the manifest per year). Deaths
   with no births (an infant born the year before, or a death recorded under
   a race no mother in the place had that year) keep OASIS's own code
   (``-5`` on 1-4 deaths); the run stops on a row with no births and a
   published rate beside deaths, or a published rate other than 0.

Not here: the module's own reading (its summary rows and breakdowns), pins
and prose, which each topic supplies.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import polars as pl

from src.etl.health.oasis import _rate_topic as rt

# =============================================================================
# Gold column names shared by the infant topics
# =============================================================================

AGE = "age_at_death"
DEATHS = "num_deaths"
BIRTHS = "num_births"
RATE = "death_rate_per_1k_births"
PER = 1_000  # rates are per 1,000 live births (the factor RATE spells)

BIRTH_DIR = rt.OASIS_ROOT / "dtt_birth"
BIRTH_MODULE = "birth"
BIRTHS_MEASURE = "Births"

DEFINITIONS_URL = "https://oasis.state.ga.us/dtt/content/DefInfantDeath.html"
KNOWN_ISSUES_URL = "https://oasis.state.ga.us/dtt/content/KDIInfantMort.html"

# =============================================================================
# Age at death (decision 1)
# =============================================================================


@dataclass(frozen=True)
class AgeAtDeath:
    """One OASIS infant period: its gold code, OASIS's measure stem (``<stem>
    Deaths`` / ``<stem> Mortality Rate``) and its ages (DefInfantDeath.html)."""

    code: str
    stem: str
    ages: str


AGES: tuple[AgeAtDeath, ...] = (
    AgeAtDeath("all", "Infant", "under 1 year, 0-364 days"),
    AgeAtDeath("neonatal", "Neonatal", "0-27 days"),
    AgeAtDeath("early_neonatal", "Early Neonatal", "0-6 days"),
    AgeAtDeath("late_neonatal", "Late Neonatal", "7-27 days"),
    AgeAtDeath("postneonatal", "Postneonatal", "28-364 days"),
)
AGE_VALUES: list[str] = [a.code for a in AGES]  # the gold enum, `all` first
# Each total and the periods that partition it (OASIS's definitions).
AGE_PARTS: dict[str, tuple[str, str]] = {
    "all": ("neonatal", "postneonatal"),
    "neonatal": ("early_neonatal", "late_neonatal"),
}
AGE_STEMS: dict[str, str] = {a.stem: a.code for a in AGES}  # recorded on the manifest


def wide(column: str, age: str) -> str:
    """The wide (one column per age at death) name while reading."""
    return f"{column}__{age}"


def age_measures(prefix: str = "") -> dict[str, str]:
    """OASIS measure -> wide column, deaths and rate for each age at death
    (``prefix``: the cohort module's ``"PPOR - "``)."""
    out: dict[str, str] = {}
    for a in AGES:
        out[f"{prefix}{a.stem} Deaths"] = wide(DEATHS, a.code)
        out[f"{prefix}{a.stem} Mortality Rate"] = wide(RATE, a.code)
    return out


def death_columns() -> list[str]:
    return [wide(DEATHS, a.code) for a in AGES]


def check_age_identities(frame: pl.DataFrame, where: str) -> int:
    """Decision 1: stop unless every row's deaths split as OASIS defines the
    periods. Returns the rows checked."""
    bad = pl.lit(False)
    for total, (a, b) in AGE_PARTS.items():
        bad = bad | (
            pl.col(wide(DEATHS, total))
            != pl.col(wide(DEATHS, a)) + pl.col(wide(DEATHS, b))
        )
    wrong = frame.filter(bad)
    if wrong.height:
        raise ValueError(
            f"{where}: infant periods do not add up on {wrong.height} rows: "
            f"{wrong.head(5)}"
        )
    return frame.height


def to_long(frame: pl.DataFrame, keys: Sequence[str]) -> pl.DataFrame:
    """Wide (a deaths and rate pair per age at death, with their ``__code``
    columns) -> one row per age at death: ``keys``, ``age_at_death``,
    ``num_deaths``, ``death_rate_per_1k_births`` and their codes."""
    parts = []
    for a in AGES:
        parts.append(
            frame.select(
                *keys,
                pl.lit(a.code).alias(AGE),
                pl.col(wide(DEATHS, a.code)).alias(DEATHS),
                pl.col(wide(DEATHS, a.code) + rt.CODE).alias(DEATHS + rt.CODE),
                pl.col(wide(RATE, a.code)).alias(RATE),
                pl.col(wide(RATE, a.code) + rt.CODE).alias(RATE + rt.CODE),
            )
        )
    return pl.concat(parts, how="vertical")


# =============================================================================
# The infant cause tree (decision 2)
# =============================================================================

CAUSE_SOURCE = "Infant Death Causes"
CAUSE_SLUG = "infantdeathc"  # _dtt.CAUSE_SOURCE_SLUGS
TOTAL_LABEL = "All Causes"

# The page's list (config/data/causesInfantDeath.json), in its order: each
# group's first entry is the group itself, the rest the causes listed in it.
# Codes follow OASIS's labels except where the label hides what the codes
# cover (ICD-10 codes from DefInfantDeath.html); the codes of the causes the
# Detailed death list shares are the same as in deaths_by_cause_detailed.
CAUSE_TREE: dict[str, list[tuple[str, str]]] = {
    "Fetal and Infant Conditions": [
        ("Fetal and Infant Conditions", "perinatal_conditions"),
        ("Prematurity", "prematurity_and_low_birth_weight"),
        ("Lack of Oxygen to the Fetus", "lack_of_oxygen_to_the_fetus"),
        ("Respiratory Distress Syndrome", "respiratory_distress_syndrome"),
        ("Birth-Related Infections", "perinatal_infections"),
    ],
    "Birth Defects": [
        ("Birth Defects", "birth_defects"),
        ("Neural Tube Defects", "nervous_system_malformations"),
    ],
    "SIDS": [
        ("SIDS", "sids"),
    ],
    "External Causes": [
        ("External Causes", "external_causes"),
        ("Motor Vehicle Crashes (MVC)", "motor_vehicle_crashes"),
        ("Falls", "falls"),
        ("Accidental Shooting", "accidental_shooting"),
        ("Drowning", "drowning"),
        ("Fire and Smoke Exposure", "fire_and_smoke_exposure"),
        ("Poisoning", "unintentional_poisoning"),
        ("Suffocation", "suffocation"),
        ("All Other Unintentional Injury", "other_unintentional_injuries"),
        ("Assault (Homicide)", "homicide"),
    ],
}

# What a code covers where the code alone is not enough: OASIS's label where
# it differs, ICD-10 codes (DefInfantDeath.html).
CAUSE_GLOSS: dict[str, str] = {
    "perinatal_conditions": (
        "OASIS: Fetal and Infant Conditions, P00-P96, conditions originating in "
        "the perinatal period"
    ),
    "prematurity_and_low_birth_weight": (
        "OASIS: Prematurity, P07, disorders related to short gestation and low "
        "birth weight"
    ),
    "lack_of_oxygen_to_the_fetus": "P20-P21, intrauterine hypoxia and birth asphyxia",
    "respiratory_distress_syndrome": "P22, respiratory distress of newborn",
    "perinatal_infections": (
        "OASIS: Birth-Related Infections, P35-P39, infections specific to the "
        "perinatal period"
    ),
    "birth_defects": (
        "Q00-Q99, congenital malformations, deformations and chromosomal abnormalities"
    ),
    "nervous_system_malformations": (
        "OASIS: Neural Tube Defects, but its codes are Q00-Q07: every congenital "
        "malformation of the nervous system, not only neural tube defects"
    ),
    "sids": "sudden infant death syndrome, R95",
    "external_causes": (
        "V01-Y97, injuries of every intent, including undetermined intent and "
        "complications of medical care"
    ),
    "motor_vehicle_crashes": "OASIS: Motor Vehicle Crashes (MVC)",
    "unintentional_poisoning": "OASIS: Poisoning, X40-X49, accidental poisoning",
    "suffocation": (
        "W75-W84, accidental suffocation: in bed, by gastric contents or food, "
        "in an airtight space or by a plastic bag (OASIS's description)"
    ),
    "other_unintentional_injuries": "OASIS: All Other Unintentional Injury",
    "homicide": "OASIS: Assault (Homicide), X85-Y09 and Y87.1",
}


def infant_causes() -> rt.CauseList:
    """The infant cause list, nested (``rt.CauseList.nested``). No group's
    listed causes cover it exactly (``complete_groups`` empty): the rest of
    ``perinatal_conditions``, ``birth_defects`` and ``external_causes`` is in
    no listed cause."""
    return rt.CauseList.nested(CAUSE_SOURCE, CAUSE_SLUG, TOTAL_LABEL, CAUSE_TREE)


def cause_description(causes: rt.CauseList) -> str:
    """Every ``cause`` value, with the hierarchy (each group, then its causes)."""

    def _value(code: str) -> str:
        return f"{code} ({CAUSE_GLOSS[code]})" if code in CAUSE_GLOSS else code

    groups = "; ".join(
        (
            f"{_value(group)} contains {', '.join(_value(c) for c in listed)}"
            if listed
            else f"{_value(group)} (no causes listed in it)"
        )
        for group, listed in (causes.groups or {}).items()
    )
    return (
        "Underlying cause of the infant's death in OASIS's infant cause list, "
        "nested: all (every infant death, OASIS's All Causes), then "
        f"{len(causes.groups or {})} groups, each containing the causes listed "
        f"after it. {groups}. A group's listed causes never overlap and never "
        "add to more than the group, nor do they add up to it (the rest of the "
        "group is in no listed cause). The groups never overlap and add to no "
        "more than all: other infant deaths (infections, respiratory and "
        "circulatory diseases, ill-defined causes other than SIDS, and more) "
        "are in none of them. Never sum across causes. ICD-10 codes of each: "
        f"{DEFINITIONS_URL}."
    )


# =============================================================================
# Births (decision 3)
# =============================================================================


def _check_birth_counts(frame: pl.DataFrame, where: str) -> None:
    coded = frame.filter(pl.col(BIRTHS + rt.CODE).is_not_null()).height
    nulls = frame[BIRTHS].null_count()
    bad = frame.filter(
        (pl.col(BIRTHS) != pl.col(BIRTHS).round(0)) | (pl.col(BIRTHS) < 0)
    ).height
    if coded or nulls or bad:
        raise ValueError(
            f"{where}: {coded} coded, {nulls} NULL, {bad} fractional or negative "
            "births: the births module was found to publish every count."
        )


def _require_same(
    left: pl.DataFrame, right: pl.DataFrame, on: list[str], col: str, what: str
) -> int:
    """Stop unless ``left`` and ``right`` hold the same keys and ``col``."""
    if left.height != right.height:
        raise ValueError(f"{what}: {left.height} rows vs {right.height}")
    if not on:  # one row each (a response with no other dimension)
        left, right, on = left.with_row_index("_k"), right.with_row_index("_k"), ["_k"]
    joined = left.join(right, on=on, how="full", suffix="_r", coalesce=True)
    bad = joined.filter(
        pl.col(col).is_null()
        | pl.col(f"{col}_r").is_null()
        | (pl.col(col) != pl.col(f"{col}_r"))
    )
    if bad.height:
        raise ValueError(f"{what}: differs on {bad.height} rows: {bad.head(5)}")
    return left.height


def read_births(year: int, checks: dict[str, int]) -> tuple[pl.DataFrame, int]:
    """Live births per place: ``Geography``, ``demographic`` (``all`` and the
    seven platform race groups, by the mother's race and ethnicity) and
    ``num_births`` (Int64), from the births module's ``none`` and
    ``race-eth`` responses for ``year``.

    Adds the rows each cross-check compared to ``checks``; returns the frame
    and the decoded rows read. ``race_unknown`` has no births here (the topic
    leaves it NULL), and the births module has no sex breakdown.
    """
    rules = rt.page_rules(BIRTH_DIR, BIRTH_MODULE)
    cols = {BIRTHS_MEASURE: BIRTHS}
    read = 0
    frames: dict[str, pl.DataFrame] = {}
    for breakdown in ("none", "race-eth"):
        (path,) = rt.response_files(BIRTH_DIR, BIRTH_MODULE, year, breakdown, None)
        frame, _ = rt.decode_file(path, rules, cols, year=year)
        read += frame.height
        _check_birth_counts(frame, path.name)
        dims = [c for c in ("Race", "Ethnicity") if c in frame.columns]
        if (frame[rt.GEO] == rt.COUNTY_SUMMARY).any():
            checks["births_county_summary_equals_georgia"] = checks.get(
                "births_county_summary_equals_georgia", 0
            ) + _require_same(
                frame.filter(pl.col(rt.GEO) == rt.COUNTY_SUMMARY).select(
                    dims + [BIRTHS]
                ),
                frame.filter(pl.col(rt.GEO) == rt.STATE).select(dims + [BIRTHS]),
                dims,
                BIRTHS,
                f"{path.name}: County Summary vs Georgia",
            )
        for dim in dims:
            total, selected = rt.LIST_TOTALS[dim]
            rest = [rt.GEO, *(d for d in dims if d != dim)]
            checks["births_selected_total_equals_all"] = checks.get(
                "births_selected_total_equals_all", 0
            ) + _require_same(
                frame.filter(pl.col(dim) == selected).select(rest + [BIRTHS]),
                frame.filter(pl.col(dim) == total).select(rest + [BIRTHS]),
                rest,
                BIRTHS,
                f"{path.name}: {selected} vs {total}",
            )
        frames[breakdown] = frame.filter(~pl.col("is_summary")).drop("is_summary")
    race_eth = frames["race-eth"]
    checks["births_race_eth_identities"] = checks.get(
        "births_race_eth_identities", 0
    ) + rt.check_race_eth_identities(
        race_eth.with_columns(is_summary=pl.lit(False)),
        [rt.GEO],
        BIRTHS,
        f"births {year}",
    )
    none = frames["none"].select(rt.GEO, pl.lit("all").alias("demographic"), BIRTHS)
    races = rt.race_eth_rows(race_eth).select(rt.GEO, "demographic", BIRTHS)
    checks["births_race_eth_all_equals_none"] = checks.get(
        "births_race_eth_all_equals_none", 0
    ) + _require_same(
        races.filter(pl.col("demographic") == "all"),
        none,
        [rt.GEO, "demographic"],
        BIRTHS,
        f"births {year}: race x ethnicity All x All vs none",
    )
    out = pl.concat([none, races.filter(pl.col("demographic") != "all")])
    return out.with_columns(pl.col(BIRTHS).cast(pl.Int64)), read


# =============================================================================
# Rates (decisions 4 and 5)
# =============================================================================


def check_rates(frame: pl.DataFrame, where: str) -> int:
    """Decision 4: stop unless ``num_deaths x 1,000 / num_births`` is every
    published rate on rows whose births are known and above 0. Returns the
    rates reproduced."""
    rows = frame.filter(
        pl.col(RATE).is_not_null() & pl.col(BIRTHS).is_not_null() & (pl.col(BIRTHS) > 0)
    )
    calc = pl.col(DEATHS) * PER / pl.col(BIRTHS)
    bad = rows.filter(
        (calc - pl.col(RATE)).abs() > 1e-9 * pl.max_horizontal(1.0, pl.col(RATE))
    )
    if bad.height:
        raise ValueError(
            f"{where}: the rate is not deaths x 1,000 / births on {bad.height} "
            f"rows: {bad.head(5)}"
        )
    return rows.height


NO_BIRTHS_REASON = (
    "no live births in the place and group (num_births 0): OASIS shows a rate "
    "of 0 (its null, zero), but a rate per 1,000 births with no births is "
    "undefined; NULL, deaths kept as published"
)
NO_BIRTHS_EVENTS_NOTE = "no_births_rows_with_deaths"


def mask_no_births(frame: pl.DataFrame, where: str) -> tuple[pl.DataFrame, int, int]:
    """Decision 5: NULL the rate wherever ``num_births`` is 0.

    Stops, masking nothing, on a row with no births whose rate is published
    beside deaths, or published other than 0 (neither is OASIS's zero
    display). Rows with deaths and no births keep OASIS's code (already
    NULL); they are counted, not masked. Rows whose births are unknown
    (NULL) are untouched. Returns the frame, the rates NULLed and the rows
    with deaths and no births.
    """
    no_births = pl.col(BIRTHS) == 0
    unexpected = frame.filter(
        no_births
        & pl.col(RATE).is_not_null()
        & ((pl.col(DEATHS) > 0) | (pl.col(RATE) != 0))
    )
    if unexpected.height:
        raise ValueError(
            f"{where}: {unexpected.height} rows with no births carry a published "
            f"rate beside deaths or a rate other than 0; report it: "
            f"{unexpected.head(5)}"
        )
    masked = int(
        frame.select((no_births & pl.col(RATE).is_not_null()).sum()).item() or 0
    )
    with_deaths = int(
        frame.select((no_births & (pl.col(DEATHS) > 0)).sum()).item() or 0
    )
    frame = frame.with_columns(
        pl.when(no_births).then(None).otherwise(pl.col(RATE)).alias(RATE)
    )
    return frame, masked, with_deaths


def rate_null_meaning(
    codes: Mapping[str, int], no_births: int, *, unknown_births: str
) -> str:
    """``null_meaning`` of the rate, worded from the OASIS codes present
    (``codes``: code -> rows, all years), the no-births mask's count, and
    the rows whose births are not published (``unknown_births``: who they
    are, e.g. the sex rows)."""
    parts = []
    for code in sorted((int(c) for c in codes), reverse=True):
        reason = rt.RATE_CODE_REASONS.get(code)
        if reason is None:
            raise ValueError(f"no wording for OASIS code {code}")
        parts.append(f"{reason} (code {code}, {codes[str(code)]:,} rows)")
    if no_births:
        parts.append(
            "no live births in the place and group (num_births 0) and no "
            "deaths, where OASIS shows 0: a rate per 1,000 births with no "
            f"births is undefined (our mask, {no_births:,} rows)"
        )
    return (
        "No rate: "
        + "; ".join(parts)
        + " (row counts are totals over all years). race_unknown rows never "
        "have one (our residual of deaths only). "
        + unknown_births
        + " Never recompute a withheld rate from the counts."
    )


# =============================================================================
# Contract quality checks the infant topics share
# =============================================================================


def age_identity_check() -> dict:
    """``all = neonatal + postneonatal`` and ``neonatal = early_neonatal +
    late_neonatal`` deaths, on every place, year, group and cause (one scan,
    conditional aggregation). A group whose deaths are all NULL there (a
    topic's race mask NULLs every cause and age together) is skipped; a
    partial NULL still fails."""
    # Aliases prefixed: `all` is a reserved word in SQL.
    cases = ", ".join(
        f"SUM(CASE WHEN {AGE} = '{a}' THEN {DEATHS} END) AS d_{a}" for a in AGE_VALUES
    )
    broken = " OR ".join(
        f"d_{total} IS NULL OR d_{total} <> d_{a} + d_{b}"
        for total, (a, b) in AGE_PARTS.items()
    )
    return {
        "name": "age_at_death_periods_add_up",
        "description": (
            "Deaths: all = neonatal + postneonatal and neonatal = early_neonatal "
            "+ late_neonatal, in every place, year, group and cause, every "
            "period present (a group the race mask NULLs is skipped)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, cause, "
            f"{cases}, COUNT(*) AS n, COUNT({DEATHS}) AS k FROM {{object}} "
            "GROUP BY year, county_fips, demographic, cause) "
            f"WHERE n <> {len(AGE_VALUES)} OR (k > 0 AND ({broken}))"
        ),
        "mustBe": 0,
    }


def _group_sums(groups: Mapping[str, Sequence[str]]) -> str:
    """SQL: per place, year, demographic, age at death and group, the group's
    deaths (``total``) and its listed causes' (``listed``)."""
    pairs = ", ".join(
        f"('{code}', '{group}')"
        for group, children in groups.items()
        for code in (group, *children)
    )
    return (
        f"SELECT year, county_fips, demographic, {AGE}, h.grp, "
        f"SUM(CASE WHEN cause = h.grp THEN {DEATHS} END) AS total, "
        f"SUM(CASE WHEN cause <> h.grp THEN {DEATHS} END) AS listed, "
        f"COUNT({DEATHS}) AS k "
        f"FROM {{object}} JOIN (VALUES {pairs}) AS h(code, grp) ON cause = h.code "
        f"GROUP BY year, county_fips, demographic, {AGE}, h.grp"
    )


def cause_hierarchy_checks(causes: rt.CauseList) -> list[dict]:
    """``_rate_topic.cause_hierarchy_checks`` with ``age_at_death`` in the
    grain (there it would add the periods together and miscount the groups):
    a group's listed causes add to no more than it; the groups add to no more
    than ``all``, every group present. A group whose deaths are all NULL there
    (a topic's race mask) is skipped; a partial NULL still fails."""
    groups = causes.groups or {}
    with_children = {g: c for g, c in groups.items() if c}
    groups_in = ", ".join(f"'{g}'" for g in groups)
    return [
        {
            "name": "listed_causes_never_exceed_their_group",
            "description": (
                "In every place, year, demographic and age at death, the causes "
                "listed in a group add to no more than the group's deaths (so "
                "none exceeds it): they never overlap, and the group holds more."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM ({_group_sums(with_children)}) WHERE "
                "k > 0 AND (total IS NULL OR listed IS NULL OR listed > total)"
            ),
            "mustBe": 0,
        },
        {
            "name": "groups_never_exceed_all",
            "description": (
                f"The {len(groups)} groups add to no more than cause = 'all' "
                "(they never overlap; some infant deaths are in none of them)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, {AGE}, "
                f"SUM(CASE WHEN cause = 'all' THEN {DEATHS} END) AS total, "
                f"SUM(CASE WHEN cause IN ({groups_in}) THEN {DEATHS} END) AS grps, "
                f"COUNT(CASE WHEN cause IN ({groups_in}) THEN 1 END) AS n, "
                f"COUNT({DEATHS}) AS k "
                f"FROM {{object}} GROUP BY year, county_fips, demographic, {AGE}) "
                f"WHERE n <> {len(groups)} OR (k > 0 AND (total IS NULL OR grps IS "
                "NULL OR grps > total))"
            ),
            "mustBe": 0,
        },
    ]


def no_births_check() -> dict:
    """Decision 5 kept enforced: no rate where births are 0."""
    return {
        "name": "no_rate_without_births",
        "description": (
            f"No rate where the place and group had no live births ({BIRTHS} 0): "
            "OASIS shows 0 there, which is undefined, so the rate is NULL (our "
            "mask)."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {BIRTHS} = 0 AND {RATE} IS NOT NULL"
        ),
        "mustBe": 0,
    }


def rate_check() -> dict:
    """Decision 4 kept enforced: the rate is deaths x 1,000 / births."""
    return {
        "name": "rate_is_deaths_per_1000_births",
        "description": (
            f"{RATE} = {DEATHS} x 1,000 / {BIRTHS} wherever both are published "
            "and births are above 0 (the components the key metric declares)."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE {RATE} IS NOT NULL AND "
            f"{BIRTHS} > 0 AND ABS({RATE} - {DEATHS} * 1000.0 / {BIRTHS}) > "
            f"1e-6 * GREATEST(1, {RATE})"
        ),
        "mustBe": 0,
    }


NO_BIRTHS_SENTENCE = (
    "A place and group with no live births (num_births 0) has no rate (NULL): "
    "OASIS shows 0 there, but a rate per 1,000 births with no births is "
    "undefined and would rank as the lowest (our mask; deaths stay as "
    "published)."
)

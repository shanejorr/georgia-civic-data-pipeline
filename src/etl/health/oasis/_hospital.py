"""Shared logic for OASIS hospital rate topics: discharges and ER visits.

The hospital modules of the OASIS Data Table Tool (``/dtt/discharge``,
``/dtt/er``, and the dementia modules ``/dtt/dischargeadrd`` and
``/dtt/eradrd``) are rate topics like the death topics, and go through the
rate-topic helper ``src/etl/health/oasis/_rate_topic.py`` (never
re-implemented here). This module adds what the hospital modules share and
the death modules do not; ``hospital_discharges_by_cause`` (built 2026-10-28)
is the first user.

1. **Measures.** :data:`DISCHARGE_MEASURES` (the discharge and dementia
   discharge modules use the same OASIS measure names) and
   :data:`ER_MEASURES` (ER and dementia ER), and what stays in bronze
   (:data:`BRONZE_ONLY_MEASURES`, :data:`NOT_SERVED_SENTENCE`): the
   deduplicated (people) measures, the significance flags and the percent
   measures (decided by Shane, 2026-10-27).
2. **Race groups only from 2016.** OASIS's hospital data records no
   ethnicity before 2016: every stay of 2000-2015 (ER visits 2002-2015) is
   ``Unknown`` ethnicity, so every platform race group (Hispanic of any race;
   the rest non-Hispanic) shows 0 stays with a published rate of 0 (OASIS's
   reporting-issues page, ``KDIMorb.html``: "Data prior to 2016 are either
   too unreliable or not available"). Those zeros are not real, so years
   before :data:`ETHNICITY_FROM` carry ``all``, ``male`` and ``female`` only:
   :func:`build_gold` reads the race x ethnicity responses only from that
   year, and :func:`check_ethnicity_unrecorded` proves on every run, from
   each earlier year's total-cause race x ethnicity rows, that no place has a
   Hispanic or non-Hispanic stay (so a re-pull with back-filled ethnicity
   stops the run). The helper's ``build_year`` always reads all three
   breakdowns, so the earlier years go through
   :func:`build_year_without_race`, which follows it step by step (the same
   private helpers, ``_read_breakdown``, ``_require_equal`` and
   ``_map_causes``) without the race x ethnicity request.
3. **Withheld all-causes age-adjusted rate** (decided by Shane, 2026-10-27).
   OASIS codes the age-adjusted rate of the cause list's total ``-3`` (a
   count above its population in some age group) for Georgia every year and
   for most counties. :func:`build_gold` tallies those codes on the total
   cause's rows per year and group (:func:`total_cause_codes`, manifest note
   ``total_cause_adjusted_codes``); :func:`withheld_total_facts` checks and
   summarizes them; :func:`adjusted_null_meaning` and
   :func:`withheld_total_sentence` word the ``null_meaning`` and the
   ``limitations`` sentence.
4. **The hospital Detailed cause list.** Discharges and ER visits share
   OASIS's Detailed list (the same page tree as mortality's), but their
   definitions differ (``DefMorb.html``: principal diagnosis, ICD-9-CM to
   September 2015 and ICD-10-CM after, injuries by external cause), so the
   codes for self-harm and assault name the injury, not a death
   (:data:`HOSPITAL_DETAILED_TREE`, :data:`HOSPITAL_CAUSE_GLOSS`,
   :func:`hospital_detailed_causes`).
5. **Shared prose:** what a stay counts and covers
   (:data:`COVERAGE_SENTENCE`), the ICD coding switch
   (:data:`ICD10CM_SENTENCE`), the ethnicity era (:func:`ethnicity_sentence`)
   and OASIS's documented reporting gaps (:data:`REPORTING_GAPS_SENTENCE`).

What an ER or dementia sibling wires: its own ``RateTopic`` (``first_year``
2002 for ER visits, 2016 for the dementia modules) with the measures here,
:func:`build_gold` instead of ``rt.build_gold`` (the ethnicity check runs
only for years before :data:`ETHNICITY_FROM`, so a module starting in 2016
reads every year through the helper), :func:`withheld_total_facts` on its
gold, and :func:`adjusted_null_meaning` for its key metric. Every figure
quoted here comes from the discharge module; ER (checked 2026-10-28: no
ethnicity 2002-2015, the same Detailed tree) must pin its own.
"""

from __future__ import annotations

import gc
import json
import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

import polars as pl

from src.etl.health.oasis import _rate_topic as rt
from src.utils.transformers import TransformManifest

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Measures
# =============================================================================

DISCHARGE_MEASURES = rt.RateMeasures(
    count="Hospital Discharges",
    crude="Hospital Discharge Rate",
    adjusted="Age-Adjusted Hospital Discharge Rate",
    count_col="num_discharges",
    crude_col="discharge_rate_per_100k",
    adjusted_col="age_adjusted_discharge_rate_per_100k",
)
ER_MEASURES = rt.RateMeasures(
    count="Emergency Room Visits",
    crude="Emergency Room Visit Rate",
    adjusted="Age-Adjusted Emergency Room Visit Rate",
    count_col="num_er_visits",
    crude_col="er_visit_rate_per_100k",
    adjusted_col="age_adjusted_er_visit_rate_per_100k",
)
# The plural noun each module's prose counts (``module`` arguments below are
# "discharge" or "er").
EVENTS: dict[str, str] = {"discharge": "stays", "er": "visits"}

# OASIS measures each module offers that no gold topic serves (the
# discharge module's list is from measureDischarge.json; ER's from
# measureER.json). The deduplicated measures count people, a different event
# (decided by Shane, 2026-10-27); the significance flags are not ratios; the
# percents are computable from the counts.
BRONZE_ONLY_MEASURES: dict[str, tuple[str, ...]] = {
    "discharge": (
        "Inpatient - SDR Significance",
        "Percent Hospital Discharge Visits by Cause",
        "Percent Hospital Discharge Visits Within State",
        "Deduplicated Hospital Discharges",
        "Deduplicated Hospital Discharge Rate",
        "Age-Adjusted Deduplicated Hospital Discharge Rate",
        "Inpatient - SDDR Significance",
        "Percent Deduplicated Hospital Discharge Visits by Cause",
        "Percent Deduplicated Hospital Discharge Visits Within State",
    ),
    "er": (
        "ER - SDR Significance",
        "Percent Emergency Room Visits by Cause",
        "Percent Emergency Room Visits Within State",
        "Deduplicated Emergency Room Visits",
        "Deduplicated Emergency Room Visit Rate",
        "Age-Adjusted Deduplicated Emergency Room Visit Rate",
    ),
}

NOT_SERVED_SENTENCE = (
    "Not served: OASIS's deduplicated measures (people rather than stays or "
    "visits), its SES-vulnerability rows and payer 'rates' (each divides by the "
    "whole place's population; payer counts and shares are their own topic), "
    "age and education breakdowns, and the significance-flag and percent "
    "measures."
)

# =============================================================================
# 2. Race groups only from 2016
# =============================================================================

# First year OASIS's hospital data records ethnicity (KDIMorb.html, "2016 and
# beyond Hospital Discharge data"); checked on every run by
# check_ethnicity_unrecorded for the years before it.
ETHNICITY_FROM = 2016
ETHNICITY_NOTE = "race_eth_not_read_before_ethnicity_recorded"


def check_ethnicity_unrecorded(
    topic: rt.RateTopic, year: int, rules, checks: dict[str, int]
) -> int:
    """Stop unless OASIS recorded no ethnicity for any stay of ``year``.

    Decodes the year's race x ethnicity responses whose request selects the
    cause list's total (``All Causes``: every stay, so it bounds every cause;
    found from the saved request body, so the other responses are not
    decoded) and requires, in every place (Georgia and the 159 counties), the
    ``All Races`` row's ``Hispanic`` and ``Not
    Hispanic`` counts to be 0 and its ``Unknown`` count to equal ``All
    Ethnicities``. Returns the number of race x ethnicity responses of the
    year (none of them is read into gold).
    """
    count = topic.measures.count_col
    slug = topic.causes.slug if topic.causes else None
    files = rt.response_files(topic.bronze_dir, topic.module, year, "race-eth", slug)
    total = topic.causes.total_label if topic.causes else None
    cols = {topic.measures.count: count}
    parts = []
    for path in files:
        stem = path.name.removesuffix(".json.gz")
        request = json.loads(path.with_name(f"{stem}.request.json").read_bytes())
        if total is not None and total not in request.get("CauseTypes", []):
            continue
        frame, _ = rt.decode_file(path, rules, cols, year=year, fill_dims=["Cause"])
        rows = frame.filter(pl.col("Race") == rt.LIST_TOTALS["Race"][0])
        if total is not None:
            rows = rows.filter(pl.col("Cause") == total)
        # County Summary repeats in every geography batch: places only.
        rows = rows.filter(pl.col(rt.GEO) != rt.COUNTY_SUMMARY)
        parts.append(rows.select(rt.GEO, "Ethnicity", count))
    if not parts:
        raise ValueError(f"{year}: no race x ethnicity response selects {total!r}")
    wide = pl.concat(parts).pivot(on="Ethnicity", index=rt.GEO, values=count)
    bad = wide.filter(
        (pl.col("Hispanic") != 0)
        | (pl.col("Not Hispanic") != 0)
        | (pl.col("Unknown") != pl.col("All Ethnicities"))
    )
    places = wide.height
    if bad.height or places != 160:
        raise ValueError(
            f"{year}: OASIS records ethnicity for some stays ({bad.height} of "
            f"{wide.height} places; {places} places, not 160): the race groups "
            f"may start before {ETHNICITY_FROM}; revisit ETHNICITY_FROM and the "
            f"prose. {bad.head(5)}"
        )
    checks["ethnicity_unrecorded_places"] = (
        checks.get("ethnicity_unrecorded_places", 0) + wide.height
    )
    return len(files)


def build_year_without_race(
    topic: rt.RateTopic,
    year: int,
    manifest: TransformManifest,
    rules,
    checks: dict[str, int],
) -> tuple[pl.DataFrame, rt.YearCounts]:
    """One year's ``all``, ``male`` and ``female`` rows, as ``rt.build_year``
    builds them, with no race x ethnicity request (years before
    :data:`ETHNICITY_FROM`).

    The same steps in the same order: the ``none`` and ``sex`` responses
    (summary rows cross-checked and dropped), the sex ``All Sexes`` row
    checked against ``none`` and dropped, the cause map, the residual cause
    when the list has one, the population of ``all``, ``male`` and ``female``
    (the population module's race groups are read and checked by
    ``rt.read_population``, then left out), and the no-population mask.
    """
    counts = rt.YearCounts()
    m = topic.measures
    values = list(m.columns.values())
    code_cols = [c + rt.CODE for c in values]
    keep = [rt.GEO, *(["Cause"] if topic.causes else [])]

    none = rt._read_breakdown(topic, rules, year, "none", checks, counts)
    none = none.select(keep + values + code_cols).with_columns(
        pl.lit("all").alias("demographic")
    )
    sex = rt._read_breakdown(topic, rules, year, "sex", checks, counts)
    sexes = rt.sex_rows(sex).select(keep + ["demographic"] + values + code_cols)
    # The sex "All Sexes" rows repeat the `none` request: cross-check, then
    # keep `none`'s copy (as rt.build_year does).
    dup = sexes.filter(pl.col("demographic") == "all")
    checks["sex_all_equals_none"] = checks.get(
        "sex_all_equals_none", 0
    ) + rt._require_equal(
        dup.select(keep + values),
        none.select(keep + values),
        keep,
        values,
        f"sex_all_equals_none {year}",
        f"{topic.module} {year}",
    )
    counts.duplicate_total_rows += dup.height
    frame = pl.concat(
        [
            none.select(keep + ["demographic"] + values + code_cols),
            sexes.filter(pl.col("demographic") != "all"),
        ],
        how="vertical",
    )
    if topic.causes:
        frame = rt._map_causes(frame, topic.causes, manifest, year)
    if topic.causes and topic.causes.residual:
        before = frame.height
        frame = rt.add_residual_cause(frame, topic.keys, m, topic.causes)
        counts.residual_rows = frame.height - before
    population, counts.population_rows = rt.read_population(year, checks)
    population = population.filter(pl.col("demographic").is_in(["all", *rt.SEX_GROUPS]))
    frame = frame.join(population, on=[rt.GEO, "demographic"], how="left")
    unmatched = frame.filter(pl.col(rt.POPULATION_COL).is_null())
    if unmatched.height:
        raise ValueError(f"{year}: no OASIS population for {unmatched.head(5)}")
    frame, counts.no_population_masked, counts.no_population_with_events = (
        rt.mask_no_population_rates(frame, m, f"{topic.module} {year}")
    )
    rt.record_no_population_mask(manifest, year, counts)
    return frame, counts


def total_cause_codes(frame: pl.DataFrame, measures: rt.RateMeasures) -> dict:
    """OASIS's codes on the age-adjusted rate of the total cause (``all``)
    rows of one year's frame (``detail_level`` attached, ``__code`` columns
    still there): ``{"state"|"county": {demographic: {code: rows}}}``, code
    ``"published"`` for a rate OASIS shows."""
    col = measures.adjusted_col
    rows = frame
    if "cause" in frame.columns:
        rows = rows.filter(pl.col("cause") == "all")
    tally = (
        rows.with_columns(
            pl.col(col + rt.CODE)
            .cast(pl.Utf8)
            .fill_null(
                pl.when(pl.col(col).is_null())
                .then(pl.lit("null"))
                .otherwise(pl.lit("published"))
            )
            .alias("_code")
        )
        .group_by("detail_level", "demographic", "_code")
        .len()
    )
    out: dict[str, dict[str, dict[str, int]]] = {}
    for level, demographic, code, n in sorted(tally.iter_rows()):
        out.setdefault(level, {}).setdefault(demographic, {})[code] = int(n)
    return out


def build_gold(
    topic: rt.RateTopic,
    years: Sequence[int],
    manifest: TransformManifest,
    *,
    race_from: int = ETHNICITY_FROM,
    drop: Sequence[DropRule] = (),
    before_year: Callable[[int, tuple, dict[str, int]], None] | None = None,
    after_drop: Callable[[pl.DataFrame, int], None] | None = None,
) -> tuple[pl.DataFrame, dict[str, dict[str, int]]]:
    """``rt.build_gold`` with race groups only from ``race_from``, and rows
    dropped by ``drop`` (:class:`DropRule`) before the year is finished.

    Per year: ``before_year(year, page rules, checks)`` if given (a topic's
    own bronze check); from ``race_from``, ``rt.build_year`` (every
    breakdown); before it, :func:`check_ethnicity_unrecorded` then
    :func:`build_year_without_race`. Then ``rt.attach_geography``, the
    year's drop rules (:func:`drop_rate_rows`), ``after_drop(frame, year)``
    if given, the total cause's age-adjusted rate codes
    (:func:`total_cause_codes`), ``rt.record_year`` and ``rt.finish_year``,
    one year in memory at a time. Notes: ``summary_row_checks``,
    ``total_cause_adjusted_codes``, :data:`ETHNICITY_NOTE` (the race x
    ethnicity responses not read), ``rows_dropped`` (with rules) and the
    ``rt.CodeTally`` notes. Returns the gold frame and the code totals.
    """
    rules = rt.page_rules(topic.bronze_dir, topic.module)
    fips = rt.county_fips_map(topic.bronze_dir)
    checks: dict[str, int] = {}
    tally = rt.CodeTally(topic.measures)
    total_codes: dict[str, dict] = {}
    not_read: dict[str, int] = {}
    dropped: dict[str, dict[str, int]] = {}
    parts = []
    for year in years:
        if before_year is not None:
            before_year(year, rules, checks)
        if year >= race_from:
            frame, counts = rt.build_year(topic, year, manifest, rules, checks)
        else:
            not_read[str(year)] = check_ethnicity_unrecorded(topic, year, rules, checks)
            frame, counts = build_year_without_race(
                topic, year, manifest, rules, checks
            )
        frame, skipped = rt.attach_geography(frame, fips)
        frame = frame.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        if any(r.applies(year) for r in drop):
            before = frame.height
            frame = drop_rate_rows(frame, counts, manifest, year, drop, topic.measures)
            dropped[str(year)] = {"rows": before - frame.height}
        if after_drop is not None:
            after_drop(frame, year)
        total_codes[str(year)] = total_cause_codes(frame, topic.measures)
        rt.record_year(manifest, topic, year, counts, skipped)
        part = rt.finish_year(topic, frame, tally)
        logger.info(
            f"{year}: {part.height:,} rows from {len(counts.files)} responses "
            f"({counts.bronze_rows:,} decoded rows)"
        )
        parts.append(part)
        del frame, part
        gc.collect()
    manifest.add_note("summary_row_checks", checks)
    manifest.add_note("total_cause_adjusted_codes", total_codes)
    manifest.add_note(
        ETHNICITY_NOTE,
        {
            "reason": (
                "OASIS recorded no ethnicity for any stay of these years "
                "(check_ethnicity_unrecorded: every place's All Races x "
                "Hispanic and Not Hispanic counts are 0 on the total cause), so "
                "the platform race groups do not exist; the race x ethnicity "
                "responses are not read into gold and the years carry all, male "
                "and female only"
            ),
            "race_eth_responses_by_year": not_read,
        },
    )
    if drop:
        manifest.add_note(
            "rows_dropped",
            {
                "rules": [
                    {"column": r.column, "value": r.value, "years": r.span}
                    for r in drop
                ],
                "by_year": dropped,
            },
        )
    codes = tally.record(manifest)
    gold = pl.concat(parts, how="vertical", rechunk=False)
    for column in {r.column for r in drop}:
        prune_gold_values(manifest, column, gold)
    return gold, codes


def ethnicity_facts(gold: pl.DataFrame, measures: rt.RateMeasures) -> dict:
    """Unknown-ethnicity shares from the total cause's rows, from
    :data:`ETHNICITY_FROM`: ``race_unknown`` / ``all`` for Georgia per year,
    and per year the county with the largest share (counties with at least
    500 stays or visits, so the share is not one of a handful)."""
    count = measures.count_col
    rows = gold.filter(
        (pl.col("year") >= ETHNICITY_FROM)
        & pl.col("demographic").is_in(["all", rt.RACE_UNKNOWN])
    )
    if "cause" in gold.columns:
        rows = rows.filter(pl.col("cause") == "all")
    wide = rows.pivot(
        on="demographic", index=["year", "county_fips"], values=count
    ).with_columns(share=pl.col(rt.RACE_UNKNOWN) / pl.col("all"))
    state = wide.filter(pl.col("county_fips").is_null()).sort("year")
    counties = wide.filter(pl.col("county_fips").is_not_null() & (pl.col("all") >= 500))
    worst = (
        counties.sort(["share", "county_fips"], descending=[True, False])
        .group_by("year", maintain_order=True)
        .first()
        .sort("year")
    )
    return {
        "georgia_unknown_share_by_year": {
            str(y): round(s, 6) for y, s in state.select("year", "share").iter_rows()
        },
        "county_unknown_share_max_by_year": {
            str(y): {"county_fips": f, "share": round(s, 6), "all": int(a)}
            for y, f, s, a in worst.select(
                "year", "county_fips", "share", "all"
            ).iter_rows()
        },
    }


def ethnicity_sentence(f: dict, event: str) -> str:
    """The ethnicity era, with figures from :func:`ethnicity_facts` (after
    Data Talk's cut; the cut carries a short lead). ``event`` is the plural
    noun ("stays")."""
    shares = f["georgia_unknown_share_by_year"]
    lo_year = min(shares, key=shares.get)
    hi_year = max(shares, key=shares.get)
    worst = max(
        f["county_unknown_share_max_by_year"].values(), key=lambda w: w["share"]
    )
    return (
        "OASIS's hospital data records no ethnicity before "
        f"{ETHNICITY_FROM} (every {event[:-1]} of earlier years is unknown "
        "ethnicity), so the race groups, which are built from race x ethnicity "
        f"(hispanic of any race, the rest non-Hispanic), start in {ETHNICITY_FROM}; "
        "earlier years have all, male and female rows only. From "
        f"{ETHNICITY_FROM} some hospitals still record no ethnicity: "
        f"{shares[lo_year]:.1%} ({lo_year}) to {shares[hi_year]:.1%} ({hi_year}) "
        f"of Georgia's {event} a year are race_unknown, almost all of unknown "
        f"ethnicity, and in some counties far more (up to {worst['share']:.0%} of "
        f"a county's {event} in a year), so the race groups' counts and rates run "
        "low, unevenly by county and year; OASIS itself advises caution with "
        "Hispanic figures."
    )


# =============================================================================
# 3. The withheld age-adjusted rate of the total cause
# =============================================================================


def withheld_total_facts(
    manifest: TransformManifest, *, state_every_year: bool
) -> dict:
    """Summarize the manifest's ``total_cause_adjusted_codes`` (the total
    cause's age-adjusted rate, per year, level and group).

    For ``all`` and each sex: the years Georgia's rate is withheld and the
    counties withheld a year, and the year the fewest counties' ``all`` rate
    is withheld. Stops unless every ``all`` and sex row without the rate is
    code ``-3`` (their counts are large, so ``-5`` or a missing population
    would be news), and unless Georgia's rate (``all``, male and female) is
    withheld every year (``state_every_year``, the discharge module) or never
    (otherwise, the ER module): the prose words one or the other. The race
    groups' rows also carry ``-2`` and ``-5`` (small groups): counted, not
    checked.
    """
    by_year = manifest.notes["total_cause_adjusted_codes"]
    big = ("all", *rt.SEX_GROUPS)
    stray: dict[str, int] = {}
    state: dict[str, list[int]] = {d: [] for d in big}
    counties: dict[str, dict[str, int]] = {d: {} for d in big}
    race_codes: dict[str, int] = {}
    for year, levels in by_year.items():
        for level, groups in levels.items():
            for demographic, codes in groups.items():
                for code, n in codes.items():
                    if demographic in big and code not in ("-3", "published"):
                        stray[f"{year} {level} {demographic} {code}"] = n
                    elif demographic not in big and code != "published":
                        race_codes[code] = race_codes.get(code, 0) + n
        for d in big:
            if levels["state"][d].get("-3"):
                state[d].append(int(year))
            counties[d][year] = levels["county"][d].get("-3", 0)
    if stray:
        raise ValueError(
            f"total cause's age-adjusted rate carries codes besides -3 on all or "
            f"sex rows: {stray}; word them in the prose"
        )
    if state_every_year and len(state["all"]) != len(by_year):
        raise ValueError(
            f"Georgia's total-cause age-adjusted rate is published in some years "
            f"(withheld in {state['all']}): revisit the prose"
        )
    withheld = {d: years for d, years in state.items() if years}
    if not state_every_year and withheld:
        raise ValueError(
            f"Georgia's total-cause age-adjusted rate is withheld in {withheld}: "
            "revisit the prose"
        )
    by_year_all = counties["all"]
    return {
        "state_withheld_years": state,
        "counties_withheld_by_year": counties,
        "counties_withheld_fewest_year": min(by_year_all, key=by_year_all.get),
        "counties_withheld_min": min(counties["all"].values()),
        "counties_withheld_max": max(counties["all"].values()),
        "sex_counties_withheld_min": min(
            min(counties[d].values()) for d in rt.SEX_GROUPS
        ),
        "sex_counties_withheld_max": max(
            max(counties[d].values()) for d in rt.SEX_GROUPS
        ),
        "race_group_total_cause_codes": race_codes,
    }


def _georgia_withheld(w: dict) -> bool:
    """Whether Georgia's all-cause rate is withheld (discharges: every year;
    ER visits: never; :func:`withheld_total_facts` allows nothing between)."""
    return bool(w["state_withheld_years"]["all"])


def withheld_total_sentence(w: dict, crude_col: str) -> str:
    """The ``limitations`` sentence on the withheld total (short; it belongs
    inside Data Talk's cut), worded for whether Georgia's is withheld."""
    counties = f"{w['counties_withheld_min']}-{w['counties_withheld_max']} counties"
    if _georgia_withheld(w):
        where = f"Georgia and {counties} a year"
    else:
        where = f"{counties} a year (never Georgia)"
    return (
        f"OASIS withholds the all-cause age-adjusted rate for {where}: use {crude_col}."
    )


def withheld_total_reason(module: str, w: dict) -> str:
    """Why OASIS withholds it, as far as the data shows (after the cut).
    ``module``: ``discharge`` (a newborn's birth is a stay) or ``er``."""
    if module == "discharge":
        return (
            "OASIS codes the withheld all-cause age-adjusted rate -3: in at "
            "least one of its age groups the place's stays outnumber its "
            "residents (a person can have several stays), probably the under-1 "
            "group, where each newborn's birth is a stay (our reading; OASIS "
            "shows no age-specific figure)."
        )
    fewest = w["counties_withheld_fewest_year"]
    n = w["counties_withheld_by_year"]["all"][fewest]
    return (
        "OASIS codes the withheld all-cause age-adjusted rate -3: in at least one "
        "of the place's age groups its ER visits outnumber its residents (a "
        "person can visit several times; OASIS shows no age-specific figure, so "
        f"which group is not known). It was withheld for the fewest counties in "
        f"{fewest} ({n}), when visits fell."
    )


def adjusted_null_meaning(
    codes: dict[str, int],
    w: dict,
    *,
    module: str,
    no_population: int,
    residual: str | None = None,
    crude_exceptions: str | None = None,
) -> str:
    """The key metric's ``null_meaning``: the total cause's withheld rate
    first (decided by Shane, 2026-10-27), then ``rt.rate_null_meaning``.

    ``crude_exceptions`` names the all, male and female rows whose crude rate
    OASIS withholds too (ER: Clinch County's women, whose visits outnumber
    them); without it the crude rate is published wherever the age-adjusted
    total is withheld."""
    event = EVENTS[module]
    counties = (
        f"{w['counties_withheld_min']}-{w['counties_withheld_max']} of the 159 "
        f"counties a year (demographic = 'all'; male and female rows "
        f"{w['sex_counties_withheld_min']}-{w['sex_counties_withheld_max']} "
        "counties a year, and many race-group rows)"
    )
    if _georgia_withheld(w):
        where = f"Georgia in every year and for {counties}:"
    else:
        where = f"{counties}, though never for Georgia."
    if crude_exceptions:
        crude = (
            "The crude rate is published on every such all, male and female row "
            f"except {crude_exceptions}, whose {event} outnumber them (OASIS "
            "withholds both rates); race-group rows often have no crude rate "
            f"either (1-4 {event}, {event} outnumbering the group, or no "
            "population)."
        )
    else:
        crude = "The crude rate is published there."
    lead = (
        f"On cause = 'all' (every one of the place and group's {event}) OASIS "
        f"withholds this rate for {where} {withheld_total_reason(module, w)} "
        f"{crude} "
    )
    return lead + rt.rate_null_meaning(
        codes,
        adjusted=True,
        residual=residual,
        event=event,
        no_population=no_population,
    )


# =============================================================================
# 4. The hospital Detailed cause list (discharges and ER visits)
# =============================================================================

# The page's "OASIS Detailed Causes" list (config/data/causeGDDS.json), in its
# order: each group's first entry is the group, the rest the causes listed in
# it; rt.check_page_cause_tree checks it. The page tree is mortality's, but
# hospital causes are principal diagnoses and injuries are coded by external
# cause (DefMorb.html), so a code follows OASIS's definition, not its label,
# where they differ: self-harm and assault are mostly survived injuries.
HOSPITAL_DETAILED_TREE: dict[str, list[tuple[str, str]]] = {
    "Infectious and Parasitic Diseases": [
        ("Infectious and Parasitic Diseases", "infectious_and_parasitic_diseases"),
        ("Blood Poisoning", "septicemia"),
        ("HIV/AIDS", "hiv_disease"),
        ("TB", "tuberculosis"),
        ("Meningitis", "meningococcal_infection"),
        ("COVID-19", "covid_19"),
    ],
    "Cancers": [
        ("Cancers", "cancers"),
        ("Oral Cancer", "oral_cancer"),
        ("Throat Cancer", "esophageal_cancer"),
        ("Stomach Cancer", "stomach_cancer"),
        ("Colon Cancer", "colorectal_cancer"),
        ("Liver Cancer", "liver_cancer"),
        ("Pancreatic Cancer", "pancreatic_cancer"),
        ("Lung Cancer", "lung_cancer"),
        ("Skin Cancer", "melanoma"),
        ("Breast Cancer", "breast_cancer"),
        ("Cervical Cancer", "cervical_cancer"),
        ("Uterine Cancer", "uterine_cancer"),
        ("Ovarian Cancer", "ovarian_cancer"),
        ("Prostate Cancer", "prostate_cancer"),
        ("Testicular Cancer", "testicular_cancer"),
        ("Bladder Cancer", "bladder_cancer"),
        ("Kidney Cancer", "kidney_cancer"),
        ("Brain Cancer", "brain_cancer"),
        ("Lymph Cancer (Hodgkin's Disease)", "hodgkin_lymphoma"),
        ("Leukemia", "leukemia"),
    ],
    "Blood Diseases (Anemias)": [
        ("Blood Diseases (Anemias)", "anemias"),
        ("Sickle Cell Anemia", "sickle_cell_anemia"),
    ],
    "Endocrine, Nutritional and Metabolic Diseases": [
        (
            "Endocrine, Nutritional and Metabolic Diseases",
            "endocrine_nutritional_and_metabolic_diseases",
        ),
        ("Diabetes", "diabetes"),
        (
            "All other Endocrine, Nutritional and Metabolic Diseases",
            "other_endocrine_nutritional_and_metabolic_diseases",
        ),
    ],
    "Mental and Behavioral Disorders": [
        ("Mental and Behavioral Disorders", "mental_and_behavioral_disorders"),
        ("Disorders Related to Drug Use", "substance_use_disorders"),
        (
            "All other Mental and Behavioral Disorders",
            "other_mental_and_behavioral_disorders",
        ),
    ],
    "Nervous System Diseases": [
        ("Nervous System Diseases", "nervous_system_diseases"),
        ("Alzheimer's Disease", "alzheimers_disease"),
        ("Parkinson's Disease", "parkinsons_disease"),
        ("All other Diseases of the Nervous System", "other_nervous_system_diseases"),
    ],
    "Major Cardiovascular Diseases": [
        ("Major Cardiovascular Diseases", "major_cardiovascular_diseases"),
        ("High Blood Pressure (Hypertension)", "hypertension"),
        ("Rheumatic Fever and Heart Diseases", "rheumatic_heart_disease"),
        ("Hypertensive Heart Disease", "hypertensive_heart_disease"),
        ("Obstructive Heart Disease (incl. Heart Attack)", "ischemic_heart_disease"),
        ("Stroke", "stroke"),
        ("Hardening of the Arteries", "atherosclerosis"),
        ("Aortic Aneurysm and Dissection", "aortic_aneurysm_and_dissection"),
        (
            "Hypertensive Heart and Chronic Kidney Disease",
            "hypertensive_heart_and_chronic_kidney_disease",
        ),
        ("All other Other Diseases of Circulatory System", "other_arterial_diseases"),
    ],
    "Respiratory Diseases": [
        ("Respiratory Diseases", "respiratory_diseases"),
        ("Flu", "influenza"),
        ("Pneumonia", "pneumonia"),
        ("Bronchitis", "bronchitis"),
        ("Emphysema", "emphysema"),
        ("Asthma", "asthma"),
        (
            "All other Chronic Lower Respiratory Diseases",
            "other_chronic_lower_respiratory_diseases",
        ),
    ],
    "Digestive System Diseases": [
        ("Digestive System Diseases", "digestive_diseases"),
        ("Alcoholic Liver Disease", "alcoholic_liver_disease"),
        (
            "All other Chronic Liver Disease and Cirrhosis",
            "other_chronic_liver_disease_and_cirrhosis",
        ),
    ],
    "Reproductive and Urinary System Diseases": [
        ("Reproductive and Urinary System Diseases", "genitourinary_diseases"),
        ("Kidney Diseases", "kidney_diseases"),
        ("Kidney Infections", "kidney_infections"),
        (
            "All other Diseases of the Genitourinary System",
            "other_genitourinary_diseases",
        ),
    ],
    "Bone and Muscle Diseases": [
        ("Bone and Muscle Diseases", "musculoskeletal_diseases"),
    ],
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
        ("Intentional Self-Harm (Suicide)", "self_harm"),
        ("Assault (Homicide)", "assault"),
        ("Legal Intervention", "legal_intervention"),
    ],
}
HOSPITAL_TOTAL_LABEL = "All Causes"
HOSPITAL_CAUSE_SOURCE = "OASIS Detailed Causes"
HOSPITAL_DEFINITIONS_URL = "https://oasis.state.ga.us/dtt/content/DefMorb.html"
HOSPITAL_ISSUES_URL = "https://oasis.state.ga.us/dtt/content/KDIMorb.html"

# Groups whose listed causes cover the whole group in OASIS's definitions
# (the "All other" cause is the rest of the chapter): the run checks they add
# up exactly (rt.cause_hierarchy_checks), in every year of both codings.
HOSPITAL_COMPLETE_GROUPS: tuple[str, ...] = (
    "endocrine_nutritional_and_metabolic_diseases",
    "mental_and_behavioral_disorders",
    "nervous_system_diseases",
    "genitourinary_diseases",
)

# What a code covers, where the code alone is not enough: OASIS's label where
# it differs, and its codes, ICD-10-CM (ICD-9-CM, before October 2015), as
# DefMorb.html lists them.
HOSPITAL_CAUSE_GLOSS: dict[str, str] = {
    "infectious_and_parasitic_diseases": "A00-B99 (001-139), with COVID-19",
    "septicemia": "OASIS: Blood Poisoning, A40-A41 (038)",
    "hiv_disease": "OASIS: HIV/AIDS, B20-B24 (042-044)",
    "tuberculosis": "OASIS: TB, A15-A19 (010-018)",
    "meningococcal_infection": (
        "OASIS: Meningitis, but its codes are A39 (036), meningococcal infection, only"
    ),
    "covid_19": "U07.1, laboratory-confirmed COVID-19",
    "cancers": "malignant neoplasms, C00-C97 (140-208)",
    "oral_cancer": "lip, oral cavity and pharynx",
    "esophageal_cancer": "OASIS: Throat Cancer, C15 (150), the esophagus",
    "colorectal_cancer": "OASIS: Colon Cancer; colon, rectum and anus",
    "lung_cancer": "trachea, bronchus and lung",
    "melanoma": "OASIS: Skin Cancer, C43 (172), melanoma only",
    "uterine_cancer": "corpus uteri and uterus, part unspecified",
    "kidney_cancer": "kidney and renal pelvis",
    "brain_cancer": "brain, meninges and central nervous system",
    "hodgkin_lymphoma": (
        "OASIS: Lymph Cancer (Hodgkin's Disease), C81 (201) only; no non-Hodgkin "
        "lymphoma"
    ),
    "anemias": "OASIS: Blood Diseases (Anemias), D50-D64 (280-285)",
    "sickle_cell_anemia": (
        "D57.0-D57.3, D57.8, D58.2 (282.5-282.6): sickle-cell disease and trait"
    ),
    "other_endocrine_nutritional_and_metabolic_diseases": "OASIS: All other ...",
    "substance_use_disorders": (
        "OASIS: Disorders Related to Drug Use, F10-F19: mental and behavioral "
        "disorders due to alcohol (most of them) and other drug use, not "
        "poisonings or overdoses"
    ),
    "other_mental_and_behavioral_disorders": "OASIS: All other ...",
    "other_nervous_system_diseases": "OASIS: All other ...",
    "major_cardiovascular_diseases": (
        "I00-I78 (390-434, 436-448), including heart failure and other heart "
        "disease, which no listed cause holds"
    ),
    "hypertension": (
        "OASIS: High Blood Pressure (Hypertension), I10, I12, I1A.0 (401, 403)"
    ),
    "rheumatic_heart_disease": "OASIS: Rheumatic Fever and Heart Diseases, I00-I09",
    "hypertensive_heart_disease": "I11 (402)",
    "ischemic_heart_disease": (
        "OASIS: Obstructive Heart Disease (incl. Heart Attack), I20-I25 "
        "(410-414, 429.2)"
    ),
    "stroke": "I60-I69 (430-434, 436-438)",
    "atherosclerosis": "OASIS: Hardening of the Arteries, I70 (440)",
    "hypertensive_heart_and_chronic_kidney_disease": (
        "I13 (404); OASIS's label was All other Diseases of Heart until March 2025"
    ),
    "other_arterial_diseases": (
        "OASIS: All other Other Diseases of Circulatory System, I72-I78 (442-448)"
    ),
    "influenza": "OASIS: Flu, J09-J11 (487)",
    "bronchitis": (
        "J40-J42 (490-491); under ICD-10-CM also COPD (J44) with bronchitis as a "
        "secondary diagnosis"
    ),
    "asthma": (
        "J45-J46 (493); under ICD-10-CM also COPD (J44) with asthma as a "
        "secondary diagnosis"
    ),
    "other_chronic_lower_respiratory_diseases": (
        "OASIS: All other Chronic Lower Respiratory Diseases, J44 and J47 (494, "
        "496); OASIS's definitions say ICD-10-CM leaves J44 out, yet the category "
        "grew several-fold after the switch"
    ),
    "digestive_diseases": "OASIS: Digestive System Diseases, K00-K93 (520-579)",
    "alcoholic_liver_disease": "K70 (571.0-571.3)",
    "other_chronic_liver_disease_and_cirrhosis": "OASIS: All other ..., K73-K74",
    "genitourinary_diseases": (
        "OASIS: Reproductive and Urinary System Diseases, N00-N99"
    ),
    "kidney_diseases": (
        "OASIS: Kidney Diseases, N00-N07, N17-N19, N25-N27 (580-589), mostly "
        "acute kidney failure"
    ),
    "other_genitourinary_diseases": (
        "OASIS: All other ..., urinary tract infections the largest part"
    ),
    "musculoskeletal_diseases": (
        "OASIS: Bone and Muscle Diseases, M00-M99 (710-739), such as knee and hip "
        "osteoarthritis"
    ),
    "perinatal_conditions": "OASIS: Fetal and Infant Conditions, P00-P96",
    "prematurity_and_low_birth_weight": "OASIS: Prematurity, P07 (765)",
    "lack_of_oxygen_to_the_fetus": (
        "P20-P21 (768), intrauterine hypoxia and birth asphyxia; ICD-10-CM has no "
        "P20-P21, so the cause has no rows from 2016: no series after 2015"
    ),
    "respiratory_distress_syndrome": "P22 (769), respiratory distress of newborn",
    "perinatal_infections": "OASIS: Birth-Related Infections, P35-P39",
    "birth_defects": "Q00-Q99 (740-759)",
    "nervous_system_malformations": (
        "OASIS: Neural Tube Defects, but its codes are Q00-Q07 (740-742): every "
        "congenital malformation of the nervous system"
    ),
    "sids": "R95 (798.0)",
    "external_causes": (
        "injuries of every intent, V00-Y97 (E800-E999), assigned by external "
        "cause when the principal diagnosis is an injury"
    ),
    "motor_vehicle_crashes": "OASIS: Motor Vehicle Crashes (MVC)",
    "accidental_shooting": "OASIS: Accidental Shooting, W32-W34 (E922)",
    "drowning": "accidental drowning and submersion",
    "fire_and_smoke_exposure": "accidental exposure to smoke, fire and flames",
    "unintentional_poisoning": (
        "OASIS: Poisoning, X40-X49 (E850-E869, E924.1): unintentional poisoning, "
        "mostly by drugs"
    ),
    "other_unintentional_injuries": "OASIS: All Other Unintentional Injury",
    "self_harm": (
        "OASIS: Intentional Self-Harm (Suicide), X60-X84, Y87.0 (E950-E959): "
        "self-harm, including suicide attempts"
    ),
    "assault": "OASIS: Assault (Homicide), X85-Y09, Y87.1 (E960-E969)",
}


def hospital_detailed_causes(slug: str = "detailed") -> rt.CauseList:
    """The hospital modules' Detailed list as a nested ``rt.CauseList``."""
    return rt.CauseList.nested(
        HOSPITAL_CAUSE_SOURCE,
        slug,
        HOSPITAL_TOTAL_LABEL,
        HOSPITAL_DETAILED_TREE,
        complete_groups=HOSPITAL_COMPLETE_GROUPS,
    )


# Georgia's ER visits for other chronic lower respiratory disease in 2014
# (ICD-9-CM) and 2017 (ICD-10-CM), which the ER gloss quotes:
# er_visits_by_cause pins them (its ICD_SHIFT) and er_visits_by_payer too.
ER_CLRD_VISITS: dict[int, int] = {2014: 3_971, 2017: 2_694}

# The ER module's glosses: the hospital glosses with the discharge-specific
# ones replaced (what a cause's ER visits are mostly made of is not known
# from the ER data, and other CLRD falls in ER visits after the ICD-10-CM
# switch where discharges grew several-fold).
ER_CAUSE_GLOSS: dict[str, str] = {
    **HOSPITAL_CAUSE_GLOSS,
    "substance_use_disorders": (
        "OASIS: Disorders Related to Drug Use, F10-F19 (291-293): mental and "
        "behavioral disorders due to alcohol and other drug use, not poisonings "
        "or overdoses; dependence and abuse (303-305) were in "
        "other_mental_and_behavioral_disorders before October 2015"
    ),
    "other_chronic_lower_respiratory_diseases": (
        "OASIS: All other Chronic Lower Respiratory Diseases, J44 and J47 (494, "
        "496); OASIS's definitions say ICD-10-CM leaves J44 out; Georgia's ER "
        f"visits fell from {ER_CLRD_VISITS[2014]:,} (2014) to "
        f"{ER_CLRD_VISITS[2017]:,} (2017)"
    ),
    "kidney_diseases": "OASIS: Kidney Diseases, N00-N07, N17-N19, N25-N27 (580-589)",
    "other_genitourinary_diseases": "OASIS: All other ...",
    "musculoskeletal_diseases": "OASIS: Bone and Muscle Diseases, M00-M99 (710-739)",
    "sids": "R95 (798.0); 0 in every place from 2016, an undocumented break",
}
CAUSE_GLOSSES: dict[str, dict[str, str]] = {
    "discharge": HOSPITAL_CAUSE_GLOSS,
    "er": ER_CAUSE_GLOSS,
}


def cause_description(causes: rt.CauseList, module: str) -> str:
    """The ``cause`` column description: every value with the module's gloss,
    each group followed by the causes listed in it. ``module``: ``discharge``
    or ``er``."""
    groups = causes.groups or {}
    gloss_of = CAUSE_GLOSSES[module]
    event = EVENTS[module]

    def _value(code: str) -> str:
        gloss = gloss_of.get(code)
        return f"{code} ({gloss})" if gloss else code

    listed = "; ".join(
        (
            f"{_value(g)} contains {', '.join(_value(c) for c in children)}"
            if children
            else f"{_value(g)} (no causes listed in it)"
        )
        for g, children in groups.items()
    )
    return (
        f"Principal diagnosis of the {event[:-1]} in OASIS's Detailed list, "
        f"nested (injuries by external cause): all (every {event[:-1]}, OASIS's "
        f"All Causes), then {len(groups)} groups, each containing the causes "
        f"listed after it ({len(causes.listed_codes)} in all). {listed}. A "
        "group's listed causes never overlap and never add to more than the "
        "group; they add up to it exactly only in "
        f"{', '.join(causes.complete_groups)}. The groups never overlap and add "
        f"to no more than all (some {event} are in none of them). Never sum "
        "across causes. Codes are ICD-10-CM (ICD-9-CM before October 2015): "
        f"{HOSPITAL_DEFINITIONS_URL}."
    )


# =============================================================================
# 5. Shared prose
# =============================================================================

COVERAGE_SENTENCE = (
    "A discharge is one inpatient stay in a non-federal acute-care hospital in "
    "Georgia, counted in the year the patient left (alive or dead), by the "
    "patient's county of residence: a person admitted twice counts twice, "
    "newborns' birth stays and deliveries are included, and stays of Georgia "
    "residents in other states' hospitals or in federal (VA and military) "
    "hospitals are not, so counties near another state's hospitals may look "
    "low."
)
# The ER counterpart (OASIS's DefMorb.html): an admitted ER patient is a
# discharge, so the two modules never count the same event.
ER_COVERAGE_SENTENCE = (
    "An ER visit is one visit to the emergency room of a non-federal hospital in "
    "Georgia, by the patient's county of residence, that did not end in an "
    "inpatient admission: OASIS counts a patient seen in the ER and admitted as "
    "a hospital discharge (hospital_discharges_by_cause) and keeps the two "
    "mutually exclusive, so no visit is counted in both. A person who visits "
    "twice counts twice, and visits of Georgia residents to other states' "
    "hospitals are not counted, so counties near another state's hospitals may "
    "look low."
)
COVERAGE_SENTENCES: dict[str, str] = {
    "discharge": COVERAGE_SENTENCE,
    "er": ER_COVERAGE_SENTENCE,
}
# Decision 7 of the helper, worded for the hospital modules: OASIS shows a
# crude rate of 0 on a group with no residents, but codes the age-adjusted
# rate itself (-2), so only the crude rate is masked (checked by the topic).
NO_POPULATION_SENTENCE = (
    "A group with no residents in a place (num_population 0) has no rate "
    "(NULL): OASIS shows a crude rate of 0 there (and withholds the "
    "age-adjusted rate itself), but a rate on no population is undefined and "
    "would rank as the lowest (our mask; the count stays 0)."
)
ICD10CM_SENTENCE = (
    "Causes are coded in ICD-9-CM until September 2015 and ICD-10-CM from "
    "October 2015, which breaks some causes' series (OASIS's reporting-issues "
    "page)"
)
REPORTING_GAPS_SENTENCE = (
    "OASIS documents reporting gaps: external causes and falls undercounted in "
    "2009 (mostly DeKalb, Fulton and Cobb residents aged 0-19); no 2012 data "
    "from Hart County Hospital (Hart and nearby counties low); and in 2013 "
    "Candler County's hospital did not report (Candler low, Bulloch, Evans, "
    "Emanuel and Tattnall slightly), with mental and behavioral disorders "
    "under-reported mainly for Clayton and Spalding residents "
    f"({HOSPITAL_ISSUES_URL})."
)


# =============================================================================
# 6. ER reporting gaps (one-year county drops)
# =============================================================================

# County-years whose all-cause ER visits fall below half the mean of the years
# either side (that mean at least ER_DROP_MIN_NEIGHBOR_MEAN): probably a
# hospital's ER records missing (our reading; kept as published). OASIS
# documents only Hart 2012 and Candler 2013, for discharges. Pinned here for
# every topic over the ER module's all-cause visits (er_visits_by_cause
# checks it on its gold, preventable_er_visits on its denominators): a re-pull
# that changes the set stops those runs.
ER_ONE_YEAR_DROPS: dict[tuple[str, int], str] = {
    ("13201", 2003): "Miller",
    ("13033", 2004): "Burke",
    ("13303", 2006): "Washington",
    ("13295", 2007): "Walker",
    ("13047", 2007): "Catoosa",
    ("13083", 2007): "Dade",
    ("13305", 2009): "Wayne",
    ("13003", 2011): "Atkinson",
    ("13069", 2011): "Coffee",
    ("13043", 2013): "Candler",
    ("13277", 2015): "Tift",
}
ER_DROP_MIN_NEIGHBOR_MEAN = 500


def one_year_drops(totals: pl.DataFrame, count_col: str) -> pl.DataFrame:
    """County-years whose visits fall below half the mean of the years either
    side (that mean at least :data:`ER_DROP_MIN_NEIGHBOR_MEAN`), with the mean
    as ``neighbors``. ``totals``: one all-cause row per county and year
    (``year``, ``county_fips``, ``count_col``)."""
    counties = totals.filter(pl.col("county_fips").is_not_null()).sort(
        "county_fips", "year"
    )
    neighbors = (
        pl.col(count_col).shift(1).over("county_fips")
        + pl.col(count_col).shift(-1).over("county_fips")
    ) / 2
    return counties.with_columns(neighbors=neighbors).filter(
        (pl.col("neighbors") >= ER_DROP_MIN_NEIGHBOR_MEAN)
        & (pl.col(count_col) < 0.5 * pl.col("neighbors"))
    )


def check_one_year_drops(totals: pl.DataFrame, count_col: str) -> pl.DataFrame:
    """:func:`one_year_drops`, stopping unless they are exactly
    :data:`ER_ONE_YEAR_DROPS`. Returns them."""
    drops = one_year_drops(totals, count_col)
    found = set(drops.select("county_fips", "year").iter_rows())
    pinned = set(ER_ONE_YEAR_DROPS)
    if found != pinned:
        raise ValueError(
            f"one-year drops moved: added {found - pinned}, gone {pinned - found}; "
            "revisit _hospital.ER_ONE_YEAR_DROPS and the prose"
        )
    return drops


# =============================================================================
# 7. Rows dropped inside the year loop
# =============================================================================


@dataclass(frozen=True)
class DropRule:
    """The rows of one value of a gold categorical, dropped in ``years``.

    Shane's rule (2026-10-29): drop a row when no value can exist, such as a
    code or payer in years it could not be recorded (and a cause no event
    ever has); keep the row with NULLs when a value exists but is withheld.
    Every dropped row must have no events (each of ``zero`` 0, never NULL)
    and no rate other than 0, so dropping changes no sum; the run stops
    otherwise. The rows are recorded as filtered with ``reason``.
    """

    column: str  # "cause", "condition", "payer", "drug_type"
    value: str
    years: tuple[int, ...]
    reason: str
    zero: tuple[str, ...] = ()  # columns that must be 0 on every dropped row

    def applies(self, year: int) -> bool:
        return year in self.years

    def expr(self, year: int | None = None) -> pl.Expr:
        """The dropped rows: of one year's frame (``year`` given, the frame
        has no ``year`` column yet) or of a frame with ``year``."""
        rows = pl.col(self.column) == self.value
        if year is None:
            return rows & pl.col("year").is_in(list(self.years))
        return rows if self.applies(year) else pl.lit(False)

    def sql(self) -> str:
        """SQL selecting the rows that would be dropped (none in gold)."""
        years = ", ".join(str(y) for y in self.years)
        return f"({self.column} = '{self.value}' AND year IN ({years}))"

    @property
    def span(self) -> str:
        """The years as text: '2016-2025', '2008-2012, 2015-2025'."""
        return ", ".join(_run_text(r) for r in _year_runs(self.years))


def _year_runs(years) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for year in sorted(years):
        if out and year == out[-1][1] + 1:
            out[-1] = (out[-1][0], year)
        else:
            out.append((year, year))
    return out


def _run_text(run: tuple[int, int]) -> str:
    return str(run[0]) if run[0] == run[1] else f"{run[0]}-{run[1]}"


def years_except(years: Sequence[int], kept: Sequence[int]) -> tuple[int, ...]:
    """``years`` without ``kept`` (a value recorded only in ``kept``)."""
    return tuple(y for y in years if y not in set(kept))


def drop_rules(
    frame: pl.DataFrame,
    rules: Sequence[DropRule],
    manifest: TransformManifest,
    *,
    year: int | None = None,
    rates: Sequence[str] = (),
) -> tuple[pl.DataFrame, dict[str, int]]:
    """Drop every rule's rows from ``frame`` (one year's, ``year`` given, or
    a frame with a ``year`` column), after proving each dropped row has each
    of the rule's ``zero`` columns 0 and every ``rates`` value NULL or 0.
    Records the rows as filtered per year with each rule's reason, each row
    once (a row two rules match counts under the first). Returns the frame
    and the rows dropped per rule value."""
    dropped: dict[str, int] = {}
    kept = frame
    for rule in rules:
        if year is not None and not rule.applies(year):
            continue
        where = rule.expr(year)
        rows = frame.filter(where)
        bad = rows.filter(
            pl.any_horizontal(
                [pl.col(c).fill_null(-1) != 0 for c in rule.zero]
                + [pl.col(c).fill_null(0) != 0 for c in rates]
                + [pl.lit(False)]
            )
        )
        if bad.height or not rows.height:
            raise ValueError(
                f"{rule.column} = {rule.value!r} ({year or rule.span}): "
                f"{rows.height} rows, {bad.height} with events or a rate: the "
                f"value was recorded; revisit the drop rule. {bad.head(5)}"
            )
        rows = kept.filter(where)  # not already dropped by an earlier rule
        by_year = (
            [(year, rows.height)]
            if year is not None
            else rows.group_by("year").len().sort("year").iter_rows()
        )
        for y, n in by_year:
            manifest.record_filtered(int(y), int(n), rule.reason)
        dropped[rule.value] = dropped.get(rule.value, 0) + rows.height
        kept = kept.filter(~where)
    return kept, dropped


def no_population_cells(frame: pl.DataFrame, measures: rt.RateMeasures) -> dict:
    """Cells the helper's no-population mask NULLed in one year's frame
    (``__code`` columns still there): population 0, the rate NULL with no
    OASIS code (OASIS showed 0)."""
    no_pop = pl.col(rt.POPULATION_COL) == 0
    return {
        col: int(
            frame.select(
                (no_pop & pl.col(col).is_null() & pl.col(col + rt.CODE).is_null()).sum()
            ).item()
        )
        for col in measures.rate_cols
    }


def drop_rate_rows(
    frame: pl.DataFrame,
    counts: rt.YearCounts,
    manifest: TransformManifest,
    year: int,
    rules: Sequence[DropRule],
    measures: rt.RateMeasures,
) -> pl.DataFrame:
    """:func:`drop_rules` on one year's rate frame (from ``rt.build_year`` and
    ``rt.attach_geography``, before ``rt.finish_year`` tallies the codes), the
    count as each rule's zero column; then the year's no-population
    masked-value events are re-recorded for the rows kept, so the manifest,
    the code tallies and the ``null_meaning`` describe served rows only."""
    rules = [
        DropRule(r.column, r.value, r.years, r.reason, (measures.count_col, *r.zero))
        for r in rules
        if r.applies(year)
    ]
    if not rules:
        return frame
    before = no_population_cells(frame, measures)
    served, _ = drop_rules(
        frame, rules, manifest, year=year, rates=list(measures.rate_cols)
    )
    after = no_population_cells(served, measures)
    for col, n in counts.no_population_masked.items():
        if before[col] != n:
            raise ValueError(f"{year} {col}: mask {n} != {before[col]} cells found")
    manifest.masked_values = [
        e
        for e in manifest.masked_values
        if not (e["reason"] == rt.NO_POPULATION_REASON and e.get("years") == [year])
    ]
    for col, n in after.items():
        manifest.record_masked(col, n, rt.NO_POPULATION_REASON, years=[year])
    return served


def prune_gold_values(
    manifest: TransformManifest, column: str, gold: pl.DataFrame
) -> None:
    """The categorical record of ``column`` keeps only the gold values left
    after a drop (``map_used`` and the bronze values still say what was
    read)."""
    mapping = manifest.categorical_mappings.get(column)
    if mapping is None:
        return
    present = set(gold[column].unique())
    mapping.gold_values_produced = [
        v for v in mapping.gold_values_produced if v in present
    ]


def full_grid_check(rows_by_year: Mapping[int, int], description: str) -> dict:
    """Contract check: every year has exactly its expected rows (a year's
    grid less the rows a :class:`DropRule` drops)."""
    cases = " ".join(f"WHEN {y} THEN {n}" for y, n in sorted(rows_by_year.items()))
    return {
        "name": "full_grid_every_year",
        "description": description,
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS n FROM {object} "
            f"GROUP BY year) WHERE n <> CASE year {cases} ELSE -1 END"
        ),
        "mustBe": 0,
    }


def dropped_rows_check(rules: Sequence[DropRule], name: str, description: str) -> dict:
    """Contract check: none of the rules' rows is in gold."""
    where = " OR ".join(r.sql() for r in rules)
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": f"SELECT COUNT(*) FROM {{object}} WHERE {where}",
        "mustBe": 0,
    }


# =============================================================================
# 8. Contract checks the hospital rate topics share
# =============================================================================


def _in(values: Sequence[str]) -> str:
    return ", ".join(f"'{v}'" for v in values)


def partition_check(
    name: str,
    parts: Sequence[str],
    description: str,
    column: str,
    *,
    count_col: str,
    grain: Sequence[str] = ("cause",),
    where: str = "",
    skip_null: bool = False,
) -> dict:
    """``column`` of the ``parts`` demographics adds up to the ``all`` row's,
    per place, year and ``grain``, on the rows ``where`` selects. For the
    count every part must be present (race_unknown has no population, so a
    population check leaves it out). ``skip_null``: leave out place-years
    whose parts carry a NULL ``column`` (the decision-3 race mask)."""
    keys = ", ".join(["year", "county_fips", *grain])
    every_part = f" OR n <> {len(parts)}" if column == count_col else ""
    scope = f"WHERE {where} " if where else ""
    masked = (
        f", COUNT(CASE WHEN demographic IN ({_in(parts)}) AND {column} IS NULL "
        "THEN 1 END) AS masked"
        if skip_null
        else ""
    )
    broken = f"total IS NULL OR parts IS NULL OR total <> parts{every_part}"
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {keys}, "
            f"SUM(CASE WHEN demographic = 'all' THEN {column} END) AS total, "
            f"SUM(CASE WHEN demographic IN ({_in(parts)}) THEN {column} END) AS parts, "
            f"COUNT(CASE WHEN demographic IN ({_in(parts)}) THEN 1 END) AS n{masked} "
            f"FROM {{object}} {scope}GROUP BY {keys}) "
            + (f"WHERE masked = 0 AND ({broken})" if skip_null else f"WHERE {broken}")
        ),
        "mustBe": 0,
    }


def counties_add_check(
    name: str,
    description: str,
    column: str,
    *,
    grain: Sequence[str] = ("cause",),
    where: str = "",
    skip_null: bool = False,
) -> dict:
    """County ``column`` adds up to Georgia's row per year, demographic and
    ``grain``, on the rows ``where`` selects. ``skip_null``: leave out the
    groups with a NULL ``column`` (the decision-3 race mask)."""
    keys = ", ".join(["year", "demographic", *grain])
    scope = f"WHERE {where} " if where else ""
    nulls = (
        f", COUNT(CASE WHEN {column} IS NULL THEN 1 END) AS nulls" if skip_null else ""
    )
    broken = "state IS NULL OR counties IS NULL OR state <> counties"
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {keys}, "
            f"SUM(CASE WHEN county_fips IS NULL THEN {column} END) AS state, "
            f"SUM(CASE WHEN county_fips IS NOT NULL THEN {column} END) "
            f"AS counties{nulls} FROM {{object}} {scope}GROUP BY {keys}) "
            + (f"WHERE nulls = 0 AND ({broken})" if skip_null else f"WHERE {broken}")
        ),
        "mustBe": 0,
    }


def _and(names: Sequence[str]) -> str:
    """'year', 'year and cause', 'year, drug_type and setting'."""
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def _scoped(where: str) -> str:
    """The rows a check reads: ``{object}``, or only the rows ``where``
    selects (SQL), as a subquery."""
    return f"(SELECT * FROM {{object}} WHERE {where})" if where else "{object}"


def race_counties_bounded_check(
    count: str,
    event: str,
    *,
    grain: Sequence[str] = ("cause",),
    where: str = "",
    suffix: str = "",
    num_counties: int = 159,
) -> dict:
    """Decision 3 keeps the race groups' county counts tested where
    :func:`counties_add_check` (``skip_null``) leaves them out: per race
    group, year and ``grain``, Georgia's ``count`` minus the unmasked
    counties' lies between 0 and the masked counties' known-race ``count``
    (all minus race_unknown, same year and ``grain``), so it is exactly 0
    where the mask NULLs no county; every county row present. ``event``:
    the plural noun ("stays"); ``where``: the rows in scope (SQL)."""
    groups = _in(rt.KNOWN_RACE_GROUPS)
    src = _scoped(where)
    keys = ", ".join(f"f.{k}" for k in ("year", "demographic", *grain))
    place = ("year", "county_fips", *grain)
    join = " AND ".join(f"f.{k} = k.{k}" for k in place)
    county = "f.county_fips IS NOT NULL"
    hidden = f"{county} AND f.{count} IS NULL"
    return {
        "name": f"race_group_counties_bounded_by_georgia{suffix}",
        "description": (
            f"For each race group, {_and(['year', *grain])}: Georgia's {event} "
            "minus the "
            "unmasked counties' are at least 0 and at most the masked counties' "
            f"known-race {event} (all minus race_unknown), so 0 where the race "
            "mask NULLs no county: there the race groups' counties add up to "
            "Georgia."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {keys}, "
            f"SUM(CASE WHEN f.county_fips IS NULL THEN f.{count} END) AS state, "
            f"COALESCE(SUM(CASE WHEN {county} THEN f.{count} END), 0) AS shown, "
            f"COALESCE(SUM(CASE WHEN {hidden} THEN k.known END), 0) AS hidden, "
            f"COUNT(CASE WHEN {hidden} AND k.known IS NULL THEN 1 END) AS open, "
            f"COUNT(CASE WHEN {county} THEN 1 END) AS n "
            f"FROM {src} f LEFT JOIN (SELECT {', '.join(place)}, "
            f"SUM(CASE WHEN demographic = 'all' THEN {count} END) - "
            f"SUM(CASE WHEN demographic = '{rt.RACE_UNKNOWN}' THEN {count} END) "
            f"AS known FROM {src} WHERE county_fips IS NOT NULL "
            f"GROUP BY {', '.join(place)}) k ON {join} "
            f"WHERE f.demographic IN ({groups}) GROUP BY {keys}) "
            f"WHERE state IS NULL OR open > 0 OR n <> {num_counties} OR "
            "state - shown < 0 OR state - shown > hidden"
        ),
        "mustBe": 0,
    }


def race_counties_exact_check(
    count: str,
    event: str,
    *,
    grain: Sequence[str] = ("cause",),
    where: str = "",
    suffix: str = "",
) -> dict:
    """The exact form of :func:`race_counties_bounded_check`, summed over the
    seven race groups: per year and ``grain`` with race rows, Georgia's race
    groups' ``count`` minus the unmasked counties' race groups' is exactly
    the masked counties' known-race ``count`` (all minus race_unknown), and
    0 where no county is masked."""
    groups = _in(rt.KNOWN_RACE_GROUPS)
    src = _scoped(where)
    keys = ", ".join(f"f.{k}" for k in ("year", *grain))
    race = f"f.demographic IN ({groups})"
    masked = "m.county_fips IS NOT NULL"
    return {
        "name": f"race_groups_masked_counties_exact{suffix}",
        "description": (
            f"For each {_and(['year', *grain])} with race rows: Georgia's race "
            "groups' "
            f"{event} minus the unmasked counties' race groups' equal the "
            f"masked counties' known-race {event} (all minus race_unknown) "
            "exactly, and 0 where the race mask NULLs no county."
        ),
        "dimension": "consistency",
        "query": (
            f"SELECT COUNT(*) FROM (SELECT {keys}, "
            f"SUM(CASE WHEN f.county_fips IS NULL AND {race} THEN f.{count} END) "
            "AS state, "
            f"COALESCE(SUM(CASE WHEN f.county_fips IS NOT NULL AND {race} "
            f"THEN f.{count} END), 0) AS shown, "
            f"COALESCE(SUM(CASE WHEN {masked} AND f.demographic = 'all' "
            f"THEN f.{count} END), 0) - COALESCE(SUM(CASE WHEN {masked} AND "
            f"f.demographic = '{rt.RACE_UNKNOWN}' THEN f.{count} END), 0) "
            "AS hidden, "
            f"COUNT(CASE WHEN {race} THEN 1 END) AS n "
            f"FROM {src} f LEFT JOIN (SELECT DISTINCT year, county_fips FROM "
            f"{src} WHERE county_fips IS NOT NULL AND demographic IN ({groups}) "
            f"AND {count} IS NULL) m ON f.year = m.year AND "
            f"f.county_fips = m.county_fips GROUP BY {keys}) "
            "WHERE n > 0 AND (state IS NULL OR state - shown <> hidden)"
        ),
        "mustBe": 0,
    }


def race_county_checks(
    count: str,
    event: str,
    *,
    grain: Sequence[str] = ("cause",),
    where: str = "",
    suffix: str = "",
) -> list[dict]:
    """The two checks that keep race groups' county counts tested under the
    race mask: :func:`race_counties_bounded_check` per race group and
    :func:`race_counties_exact_check` over the seven (``suffix`` names them
    apart when a topic runs them on two counts)."""
    kw = {"grain": grain, "where": where, "suffix": suffix}
    return [
        race_counties_bounded_check(count, event, **kw),
        race_counties_exact_check(count, event, **kw),
    ]


# =============================================================================
# 9. Codes that could not be recorded (decision 1, Shane 2026-10-29)
# =============================================================================

# ICD-10-CM (from October 2015) has no P20-P21, so OASIS's
# lack_of_oxygen_to_the_fetus has no stay or visit from 2016 in either module
# (2015 mixes the codings and keeps its ICD-9-CM stays).
NO_ICD10CM_CAUSE = "lack_of_oxygen_to_the_fetus"
NO_ICD10CM_FROM = 2016
NO_ICD10CM_REASON = (
    "code_not_in_icd10cm (decision 1, Shane 2026-10-29): "
    "lack_of_oxygen_to_the_fetus is P20-P21, which ICD-10-CM (from October "
    "2015) does not have, so no stay or visit can carry it from 2016; its rows "
    "(0 in every place, group and payer) are dropped, not served as zeros"
)


def no_icd10cm_rules(years: Sequence[int]) -> tuple[DropRule, ...]:
    """The hospital Detailed list's cause that ICD-10-CM cannot record: its
    rows of ``years`` from :data:`NO_ICD10CM_FROM`."""
    dropped = tuple(y for y in years if y >= NO_ICD10CM_FROM)
    if not dropped:
        return ()
    return (DropRule("cause", NO_ICD10CM_CAUSE, dropped, NO_ICD10CM_REASON),)


# =============================================================================
# 10. Race rows where race or ethnicity is mostly unknown (decision 3)
# =============================================================================


def mask_unknown_race(
    gold: pl.DataFrame,
    manifest: TransformManifest,
    *,
    count: str,
    columns: Sequence[str],
    total: pl.Expr,
) -> tuple[pl.DataFrame, dict]:
    """Decision 3 (Shane, 2026-10-29) on a finished gold frame, through
    ``_rate_topic``'s shared mask: the unknown share is ``race_unknown`` /
    ``all`` of ``count`` on the place-year's total rows (``total`` selects
    them, e.g. cause = 'all'), and above ``rt.UNKNOWN_RACE_SHARE_MAX`` every
    known race group's ``columns`` of that place-year are NULL (rows,
    populations, the all, sex and race_unknown rows kept). Records the mask
    on the manifest. Returns the frame and its figures for the prose."""
    shares = rt.unknown_race_shares(gold, count=count, total=total)
    masked, over, cells = rt.mask_unknown_race(gold, shares, columns=columns)
    rt.record_unknown_race_mask(manifest, over, cells)
    by_year = dict(over.group_by("year").len().sort("year").iter_rows())
    if over.filter(pl.col("county_fips").is_null()).height:
        raise ValueError("Georgia's race rows are masked: revisit the prose")
    facts = {
        "place_years": over.height,
        "counties": over["county_fips"].n_unique(),
        "place_years_by_year": {str(y): int(n) for y, n in by_year.items()},
        "cells": {c: int(sum(v.values())) for c, v in cells.items()},
    }
    manifest.add_note("unknown_race_mask", facts)
    return masked, facts


def race_mask_null_meaning(
    facts: Mapping,
    event: str,
    *,
    kept: str = "the all, sex and race_unknown rows and the population are kept",
) -> str:
    """The ``null_meaning`` clause for a masked column (decision 3).
    ``kept``: what the mask leaves (a topic with no population names its own
    kept rows and masked columns)."""
    return (
        "NULL on the race groups' rows (hispanic and the six non-Hispanic "
        f"groups) of {facts['place_years']:,} county-years where race or "
        f"ethnicity is unknown for more than 20% of the county-year's {event} "
        "(race_unknown / all on the topic's total): our mask, OASIS's own 20% "
        f"threshold for missing items; {kept}."
    )


def counties_add_up_sentence(race_from: int | None = None) -> str:
    """``limitations``: counties add up to Georgia except where the race
    mask (decision 3) NULLs a race group's county counts. ``race_from``: the
    first year with race rows, when the topic starts before it."""
    since = f" from {race_from}" if race_from else ""
    return (
        f"Counties add up to Georgia, except race groups{since}, whose counts "
        "are NULL in the county-years the race mask covers (Georgia's race rows "
        "count every county, so a race group's counties add up to less there)."
    )


# USAGE and a rate's description: pooling a race group over counties.
RACE_POOL_SENTENCE = (
    "The race mask NULLs a race group's counts in the county-years it covers "
    "(not Georgia's), so pool only rows that have a count: a race group pooled "
    "over counties then leaves those county-years out and is not Georgia's "
    "figure; use Georgia's own row."
)
RACE_ADD_UP_CLAUSE = (
    "The race groups add up to all (except in the county-years the race mask NULLs)"
)


def served_race_pins(
    gold: pl.DataFrame, pins: Sequence[dict], measures: rt.RateMeasures
) -> None:
    """Re-check, on the race-masked gold, the pins of race-group rows the
    prose quotes: a re-pull that puts one in a masked county-year stops the
    run instead of quoting a figure the topic no longer serves."""
    race = [p for p in pins if p.get("demographic") in rt.KNOWN_RACE_GROUPS]
    rt.assert_pins(gold, race, measures)


def top_row(
    frame: pl.DataFrame,
    col: str,
    keys: Sequence[str],
    *,
    descending: bool = True,
) -> dict:
    """The row with the highest (``descending``) or lowest non-NULL ``col``,
    ties broken by ``keys`` ascending (Georgia's NULL county last), so prose
    that quotes it is the same every run."""
    return (
        frame.filter(pl.col(col).is_not_null())
        .sort(
            [col, *keys],
            descending=[descending] + [False] * len(keys),
            nulls_last=True,
        )
        .row(0, named=True)
    )


def highest_row(
    frame: pl.DataFrame, col: str, keys: Sequence[str], *, tie_col: str = "cause"
) -> dict:
    """:func:`top_row`, plus ``tied``: the other ``tie_col`` values with the
    same ``col`` in the same row of every other key (a cause and its group on
    the same few events), by name."""
    row = top_row(frame, col, keys)
    same = frame.filter(pl.col(col) == row[col])
    for k in keys:
        if k != tie_col:
            same = same.filter(
                pl.col(k).is_null() if row[k] is None else pl.col(k) == row[k]
            )
    return row | {"tied": sorted(v for v in same[tie_col] if v != row[tie_col])}


def tied_text(row: Mapping, tie_col: str = "cause") -> str:
    """``row``'s ``tie_col`` and its ``tied`` values, as prose ("all,
    alzheimers_disease and alzheimers_disease_unspecified")."""
    names = [row[tie_col], *row.get("tied", [])]
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} and {names[-1]}"


def nulls_only_where_masked_check(
    count: str, nullable: Sequence[str], *, total_where: str
) -> dict:
    """Contract check, the converse of ``rt.unknown_race_check``: each of
    ``nullable`` (columns NULL only by the decision-3 mask) is NULL only on a
    known race group's row of a place-year above the threshold."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    nulls = " OR ".join(f"f.{c} IS NULL" for c in nullable)
    t = rt.UNKNOWN_RACE_SHARE_MAX
    return {
        "name": "counts_null_only_where_race_mostly_unknown",
        "description": (
            f"{', '.join(nullable)} are NULL only on the race groups' rows of a "
            f"place-year whose unknown share is above {t:.0%} (the race mask)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} f LEFT JOIN ("
            "SELECT year, county_fips, "
            f"MAX(CASE WHEN demographic = 'all' THEN {count} END) AS t_all, "
            f"MAX(CASE WHEN demographic = '{rt.RACE_UNKNOWN}' THEN {count} END) "
            f"AS t_unknown FROM {{object}} WHERE {total_where} "
            "GROUP BY year, county_fips) t ON f.year = t.year AND "
            "f.county_fips IS NOT DISTINCT FROM t.county_fips "
            f"WHERE ({nulls}) AND NOT (f.demographic IN ({groups}) AND "
            f"COALESCE(t.t_all, 0) > 0 AND t.t_unknown > {t} * t.t_all)"
        ),
        "mustBe": 0,
    }


def race_mask_checks(
    count: str, columns: Sequence[str], nullable: Sequence[str], *, total_where: str
) -> list[dict]:
    """Decision 3's two contract checks: no race group's figure where the
    place-year's unknown share is above the threshold
    (``rt.unknown_race_check``), and ``nullable`` NULL nowhere else."""
    return [
        rt.unknown_race_check(count, columns, total_where=total_where),
        nulls_only_where_masked_check(count, nullable, total_where=total_where),
    ]


def skip_null_rows(check: dict, column: str) -> dict:
    """A contract check run only on the rows whose ``column`` is not NULL:
    a race-masked place-year's race rows are NULL on every cause, so the
    check's per-group sums leave them out whole."""
    return check | {
        "query": check["query"].replace(
            "{object}", f"(SELECT * FROM {{object}} WHERE {column} IS NOT NULL)"
        ),
        "description": (
            f"{check['description']} Rows the race mask NULLs are left out."
        ),
    }


def present_count_sql(
    values: Sequence[str], rules: Sequence[DropRule], column: str
) -> str:
    """SQL for how many of ``values`` have rows in a group's year: their
    number less one for each rule of ``column`` that drops one of them in
    that year (the query it goes in has ``year``)."""
    terms = "".join(
        f" - (CASE WHEN year IN ({', '.join(str(y) for y in r.years)}) "
        "THEN 1 ELSE 0 END)"
        for r in rules
        if r.column == column and r.value in values
    )
    return f"({len(values)}{terms})" if terms else str(len(values))

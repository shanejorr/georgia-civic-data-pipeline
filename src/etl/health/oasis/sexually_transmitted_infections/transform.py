"""Transform OASIS STD data into sexually_transmitted_infections.

New cases of sexually transmitted infections among Georgia residents, by
county of residence and infection (chlamydia, gonorrhea, the syphilis stages,
chancroid and LGV, and their total), Georgia and its 159 counties,
2000-2023: OASIS's age-adjusted case rate per 100,000 (key metric), its
crude case rate per 100,000, the number of cases and OASIS's population,
overall, by race and ethnicity (platform race groups) and by sex.

Bronze: the shared directories ``data/bronze/health/oasis/dtt_std`` (the STD
module's GetData responses: one ``none``, ``race-eth`` and ``sex`` response
a year, each with all 12 causes) and ``data/bronze/health/oasis/dtt_population``
(OASIS's population module, for ``num_population``). ``topic-status.yaml``
lists both in this topic's own ``bronze:`` field; ``congenital_syphilis``
keeps the ``&id014`` anchor. Reading, the suppression-aware cross-checks, the
race and sex rows, ``race_unknown``, the unknown-share bounds, the row drops
and the shared prose are
``src/etl/health/oasis/_std.py`` (written with this topic, which
``congenital_syphilis`` will share); it reuses the rate-topic helper's public
pieces (``_rate_topic``), never ``_rate_topic.build_gold``, which stops on
the coded counts this module has.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SINGLE TOPIC, family 1 "sexually transmitted infection case", shared with
``congenital_syphilis``): cases, the crude case rate and the age-adjusted case
rate measure the same event; the population is the crude rate's denominator.
Congenital syphilis is the same event family but its rate divides by live
births (no age-adjusted rate), so it is its own topic: its rows are read and
recorded as filtered here.

Key metric (§4c): ``age_adjusted_sti_case_rate_per_100k``
(``rate_per_population``), as every OASIS rate topic, with **no
``metric_component``** (Shane's 2026-10-27 precedent for age-adjusted rates).
``pooled_rates`` declares ``sti_case_rate_per_100k`` = ``num_sti_cases`` /
``num_population`` (x 100,000, the factor its name spells), which
``_rate_topic.check_crude_rate`` proves on every published crude rate (CDC's
national STI rates are crude, so the crude rate is the one to compare).

Decisions (the run report lists each as made here):

1. **Years 2000-2023**: the page ends in 2023 (no 2024 or 2025 on OASIS,
   checked 2026-10-25); pinned (``_std.EXPECTED_YEARS``).
2. **The state row is OASIS's ``Georgia`` row.** It also counts cases placed
   in no county (Georgia minus OASIS's County Summary, the counties' sum:
   0-40 a year in 2000-2010, 382-472 in 2011-2013, 36 in 2014, none from
   2015), so the published counties never add up to it.
3. **Infections.** The 10 categories never overlap: OASIS's ``Selected Causes
   Total`` is their sum on every response where all are published, and it
   falls 0-17 short of the STI total (``all``, OASIS's "All STD Except
   Congenital Syphilis") in 2000-2014 (Georgia; equal from 2015, a quality
   check). No residual is computed: it could print county counts of 1-4
   OASIS never shows.
4. **Suppression is OASIS's** (``_std`` decision 1, DefSTD.html): county
   counts of 1-4 (``-7``) and any count of a group under 100 residents with a
   case (``-6``) are NULL with their rates; rates on 1-4 cases (``-5``) are
   NULL. No platform suppression; no published county count is 1-4 (a
   quality check), race_unknown aside: it is NULL only where OASIS hides a
   count it subtracts (``all``, ``hispanic`` or a non-Hispanic race;
   Shane's looser rule, 2026-10-29, ``_std`` decision 3). Where OASIS hides
   only its own unknown-ethnicity or unknown-race cell, race_unknown is
   given: OASIS's table gives the same figure (All - Hispanic - Not
   Hispanic, plus Not Hispanic - the races), so it reveals nothing hidden;
   in a county it can then be 1-4 (3,087 values the strict rule withheld).
5. **No rate on no population** (the rate helper's decision 7): OASIS shows
   rates of 0 for a group with no residents; both rates NULL there, count
   kept (0), each column and year a masked-value event.
6. **Retired syphilis stages dropped** (Shane, 2026-10-29, decision 1: drop
   a row when no value can exist): since 2014 OASIS counts unknown-latency
   syphilis inside late latency (DefSTD.html; late latency 700 -> 1,130,
   unknown latency 302 -> 0, Georgia 2013 -> 2014), and neurosyphilis is 0
   everywhere from 2006 (27 in 2004, 4 in 2005; undocumented). A 0 there is
   a category no longer used, not an absence of cases, so
   ``unknown_latency_syphilis`` from 2014 and ``neurosyphilis`` from 2006
   have no rows (``RETIRED_DROPS``, through ``_std.apply_drops``, which
   proves every dropped count was 0 and records the rows as filtered); the
   run proves each stage had cases the year before. The contract's
   ``value_coverage`` gives each infection's last year.
7. **Race groups not recorded: rows dropped** (``_std`` decision 5; Shane's
   rule of 2026-10-29). pacific_islander 2000-2007 and multiracial
   2000-2007 and 2009 have no case of any STI anywhere though 3,492-4,924
   non-Hispanic Georgians were Pacific Islander and 68,636-136,447
   multiracial in those years (OASIS's population module, on the manifest
   note ``prose_facts``; review fix of 2026-10-30, which corrected "tens of
   thousands ... in each group"): no value was recorded, so none is
   withheld, and the rows are dropped, as decision 6's. The run proves no
   other race group has a statewide zero year
   (``_std.check_no_other_statewide_zero``).
8. **Unknown sex** (at most 1.5% of Georgia's cases a year) is in ``all``
   only.
9. **Pinned figures** (probe values and every figure the prose quotes):
   Georgia 2023 109,777 cases, crude 992.2, age-adjusted 1,004.6 (the
   structure doc's probe); the 2016 Grady and 2020 COVID-19 breaks; the 2014
   stage change; the 2019 race recording change; Georgia's small race
   groups' 2021-2023 fall (multiracial 366 -> 108 -> 66, native_american
   148 -> 103 -> 63, pacific_islander 67 -> 61 -> 34 while all STIs hold:
   a probable recording break, our reading, caveated after the cut; review
   judgment of 2026-10-30); ``_std.assert_pins`` stops the run if any
   moves. Pins are checked before decision 10's mask (some quote OASIS's
   race-group figures the mask NULLs); the small groups' are checked again
   after it (they are served).
10. **Race mask at 20% unknown** (Shane, 2026-10-29, decision 3, applied to
   STI too): where race or ethnicity is unknown for more than 20% of a
   place-year's cases (``infection = 'all'``), every count and rate of the
   seven race groups is NULL for every infection that place-year; the row,
   ``num_population``, the all, sex and race_unknown rows stay
   (``_std.mask_race_groups`` over ``rt.mask_unknown_race``, recorded with
   ``rt.record_unknown_race_mask``,
   kept by ``rt.unknown_race_check``). The share is ``race_unknown`` ÷
   ``all`` where race_unknown is published; where OASIS hides a count it
   is bounded on OASIS's whole race x ethnicity table of the place
   (``_std.unknown_share_bounds``: all 32 cells and their row and column
   identities, exact since the second review round of 2026-10-30; the
   first read 11 cells), the county-years whose total OASIS hides
   included; where that range straddles 20%, the year's joint program
   bounds it again (third review round, 2026-10-30, the orchestrator's
   ruling that any identity OASIS's tables satisfy counts): the race x
   ethnicity tables of all STIs and the 10 infections for Georgia, every
   county and County Summary together, all STIs = the infections' sum per
   cell from 2015 and at least it before (proved on every fully published
   cell, ``_std.check_parts_identity``), County Summary = the counties' sum
   and Georgia >= County Summary (``_std.JointProgram``). The mask applies
   where the share is surely above 20%; place-years whose range still
   straddles 20% stay unmasked (manifest note ``unknown_share_outcomes``,
   with the place-years the joint program settled). Georgia: 41-53%
   unknown 2000-2018, 22% in 2019-2020 (masked), 16-18% in 2021-2023
   (kept). The contract lists the place-years left unmasked and checks the
   mask both ways (``race_mask_list_checks``).

Reading: gzipped JSON API responses, which ``read_bronze_file`` does not
read. Each response goes through the shared decoder (``_dtt.decode``, which
raises unless the value count is exactly rows x measures, so no row can be
lost silently); ``decode_file`` also stops on a missing measure or a
negative value left after decoding. Rows per response are on the manifest
(``files_processed``), and every decoded row not carried to gold is recorded
as filtered with its reason.

Dedup tie-break: a documented no-op (each key is built once; ``sort_col`` =
``num_sti_cases`` would keep the published count), after the collision guard
(``_std.finish_year``).

§4b masks: decisions 5 and 10 (decisions 6 and 7 drop rows). Counts are
whole numbers >= 0 and rates >= 0
wherever published; extreme-but-conceivable rates (small groups) are
preserved (the highest is on the manifest note ``prose_facts``).

Quality checks authored (§15b): crude rate = cases / population x 100,000;
rates NULL on 1-4 cases and wherever the count is hidden; zero cases ->
crude rate 0 where published; no rate without population; no county count
of 1-4 outside race_unknown; Georgia's all and sex counts always
published, its race groups' NULL only where masked; race_unknown has no
population or rate; population present except race_unknown and the same on
every infection; the infections never exceed all and add up to it from
2015; race groups add up to all where published and never exceed it; male +
female never exceed all; the groups' populations add up; county counts plus
one per hidden county cell never exceed Georgia's; county populations add
up to Georgia's; the dropped rows stay dropped; the race mask holds; the
full grid (less the dropped rows); tract_geoid NULL; year >= 2000; the
race mask both ways against the listed unmasked place-years (a race
group's count NULL outside the mask only beside a NULL race_unknown, and
1-4 by the infections' identity where the group has 100+ residents).

Usage:
    uv run python -m src.etl.health.oasis.sexually_transmitted_infections.transform
"""

from __future__ import annotations

import gc
import logging
from pathlib import Path

import polars as pl

from src.datatalk.answerer import _truncate_at_sentence
from src.etl.health.oasis import _rate_topic as rt
from src.etl.health.oasis import _std
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "sexually_transmitted_infections"
BRONZE_DIR = _std.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/sexually_transmitted_infections")
EXPECTED_YEARS = _std.EXPECTED_YEARS
YEARS_TEXT = f"{EXPECTED_YEARS[0]}-{EXPECTED_YEARS[-1]}"

INFECTION = "infection"
MEASURES = _std.measures(
    count_col="num_sti_cases",
    crude_col="sti_case_rate_per_100k",
    adjusted_col="age_adjusted_sti_case_rate_per_100k",
)
LAYOUT = _std.Layout(measures=MEASURES, category=INFECTION)
# The gold layout (the rate helper's columns with `infection` for `cause`).
STANDARD_COLUMNS = LAYOUT.standard_columns
TARGET_TYPES = LAYOUT.target_types
METRIC_COLUMNS = LAYOUT.metric_columns  # key metric, crude, count, population
NATURAL_KEYS = LAYOUT.natural_keys
KEY_METRIC = MEASURES.adjusted_col
CRUDE = MEASURES.crude_col
COUNT = MEASURES.count_col
POPULATION = rt.POPULATION_COL

# =============================================================================
# 2. The infections (OASIS label -> gold code)
# =============================================================================

# The STI half of OASIS's "Sexually Transmitted Diseases" list, in the page's
# order (config/data/causesSTD.json); Congenital Syphilis is its own topic.
INFECTIONS: dict[str, str] = {
    _std.STI_TOTAL: "all",
    "Chancroid": "chancroid",
    "Chlamydia": "chlamydia",
    "Gonorrhea": "gonorrhea",
    "LGV": "lymphogranuloma_venereum",
    "Syphilis, primary": "primary_syphilis",
    "Syphilis, secondary": "secondary_syphilis",
    "Syphilis, early non-primary non-secondary": (
        "early_non_primary_non_secondary_syphilis"
    ),
    "Syphilis, late latency": "late_latent_syphilis",
    "Syphilis, unknown latency": "unknown_latency_syphilis",
    "Syphilis, neuro-": "neurosyphilis",
}
CATEGORIES = [c for c in INFECTIONS.values() if c != "all"]
NUM_CATEGORIES = len(CATEGORIES)  # 10

# Decision 6: stages OASIS stopped using -> the first year dropped.
RETIRED: dict[str, int] = {"unknown_latency_syphilis": 2014, "neurosyphilis": 2006}
RETIRED_REASON = {
    "unknown_latency_syphilis": (
        "unknown_latency_syphilis from 2014: OASIS counts unknown-latency "
        "syphilis inside late latency since 2014 (DefSTD.html) and shows 0 "
        "everywhere, a stage no longer used, not an absence of cases; rows "
        "dropped (no value can exist)"
    ),
    "neurosyphilis": (
        "neurosyphilis from 2006: OASIS shows 0 everywhere from 2006 (27 cases "
        "in 2004, 4 in 2005; undocumented, probably counted under its stage), "
        "a category no longer used, not an absence of cases; rows dropped (no "
        "value can exist)"
    ),
}
RETIRED_DROPS = [
    _std.RowDrop(
        INFECTION,
        infection,
        tuple(range(first, EXPECTED_YEARS[-1] + 1)),
        RETIRED_REASON[infection],
    )
    for infection, first in RETIRED.items()
]
# Decisions 6 and 7: every row a year drops.
DROPS = [*RETIRED_DROPS, *_std.unrecorded_drops()]

NUM_PLACES = 160  # Georgia + 159 counties


def rows_in_year(year: int) -> int:
    """The full grid of a year, less decisions 6 and 7's dropped rows."""
    demographics = len(rt.DEMOGRAPHICS) - sum(
        year in years for years in _std.UNRECORDED.values()
    )
    infections = len(INFECTIONS) - sum(year >= first for first in RETIRED.values())
    return NUM_PLACES * demographics * infections


ROWS_BY_YEAR = {year: rows_in_year(year) for year in EXPECTED_YEARS}
# Decision 10: the rate and count columns the race mask NULLs.
MASKED_COLUMNS = [COUNT, *MEASURES.rate_cols]

# =============================================================================
# 3. Pins (Georgia unless a county is named; rates at OASIS's 0.1)
# =============================================================================


def _ga(year: int, infection: str, demographic: str = "all", **values) -> dict:
    return _std.pin(None, year, demographic, {INFECTION: infection}, **values)


GA_2023 = {COUNT: 109_777, CRUDE: 992.2, KEY_METRIC: 1004.6}
GA_2000 = {COUNT: 52_621, CRUDE: 639.6, KEY_METRIC: 594.9}
COVID = {2019: 67_953, 2020: 61_990, 2021: 67_872}  # chlamydia
GRADY = {"chlamydia": (56_215, 61_315), "gonorrhea": (15_705, 20_151)}  # 2015, 2016
STAGE_2014 = {"late_latent_syphilis": (700, 1_130)}  # 2013, 2014
UNKNOWN_LATENCY_2013 = 302
NEURO = {2004: 27, 2005: 4}
# 2018, 2019: the race recording change (OASIS's figures; the race mask NULLs
# black's, so the prose gives its change as a percentage).
RACE_2019 = {
    "race_unknown": (41_212, 21_266),
    "black": (36_302, 53_876),
    "all": (89_975, 94_978),
}
FIRST_RECORDED = {"multiracial": (2008, 3), "pacific_islander": (2008, 11)}
# Georgia's small race groups (all STIs) fall over 2021-2023, the only years
# its race rows are served, while all STIs hold: a probable recording break
# (our reading; on the DPH asks list). Pinned before and after the race mask.
SMALL_GROUPS_2021_2023 = {
    "multiracial": (366, 108, 66),
    "native_american": (148, 103, 63),
    "pacific_islander": (67, 61, 34),
    "all": (106_467, 111_394, 109_777),
}
# Rockdale County's 2000 count: about five times its 2001-2008 counts while
# Georgia's total barely moves (pre-2005 counties are as the case report
# states; OASIS's data issues page says nothing of it). Since the third
# review round's mask it holds the highest age-adjusted rate (female, all
# STIs), so the prose caveats it (facts gives the 2001-2008 range).
SPIKE = {"county_fips": "13247", "name": "Rockdale", "year": 2000, COUNT: 2_750}
SPIKE_LATER = (2001, 2008)
SMALL_GROUP_PINS = [
    _ga(y, "all", demo, **{COUNT: n})
    for demo, counts in SMALL_GROUPS_2021_2023.items()
    for y, n in zip((2021, 2022, 2023), counts, strict=True)
]
# Georgia's cases placed in no county (Georgia minus OASIS's County Summary,
# all STIs): ranges quoted per era; none from 2015 (unassigned_facts checks).
NO_COUNTY_ERAS = ((2000, 2010), (2011, 2013), (2014, 2014))
FULTON_2023 = {COUNT: 18_714, CRUDE: 1727.9, KEY_METRIC: 1620.8}

PINS = [
    _ga(2023, "all", **GA_2023),
    _ga(2000, "all", **GA_2000),
    _std.pin("13121", 2023, "all", {INFECTION: "all"}, **FULTON_2023),
    _ga(2004, "lymphogranuloma_venereum", **{COUNT: 1}),
    *[_ga(y, "chlamydia", **{COUNT: n}) for y, n in COVID.items()],
    *[
        _ga(y, inf, **{COUNT: n})
        for inf, pair in GRADY.items()
        for y, n in zip((2015, 2016), pair, strict=True)
    ],
    *[
        _ga(y, "late_latent_syphilis", **{COUNT: n})
        for y, n in zip((2013, 2014), STAGE_2014["late_latent_syphilis"], strict=True)
    ],
    _ga(2013, "unknown_latency_syphilis", **{COUNT: UNKNOWN_LATENCY_2013}),
    *[_ga(y, "neurosyphilis", **{COUNT: n}) for y, n in NEURO.items()],
    *[
        _ga(y, "all", demo, **{COUNT: n})
        for demo, pair in RACE_2019.items()
        for y, n in zip((2018, 2019), pair, strict=True)
    ],
    *[_ga(y, "all", demo, **{COUNT: n}) for demo, (y, n) in FIRST_RECORDED.items()],
    _ga(2010, "all", "multiracial", **{COUNT: 37}),
    *SMALL_GROUP_PINS,
    _std.pin(
        SPIKE["county_fips"],
        SPIKE["year"],
        "all",
        {INFECTION: "all"},
        **{COUNT: SPIKE[COUNT]},
    ),
]

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def check_retired(gold: pl.DataFrame) -> None:
    """Decision 6: the dropped rows are gone (``_std.apply_drops`` proved
    every count was 0), and each stage had Georgia cases the year before."""
    for infection, first in RETIRED.items():
        rows = gold.filter((pl.col(INFECTION) == infection) & (pl.col("year") >= first))
        if rows.height:
            raise ValueError(f"{infection} from {first}: {rows.height} rows left")
        before = gold.filter(
            pl.col("county_fips").is_null()
            & (pl.col("demographic") == "all")
            & (pl.col(INFECTION) == infection)
            & (pl.col("year") == first - 1)
        )[COUNT].item()
        if not before:
            raise ValueError(f"{infection}: no cases in {first - 1}; re-pin RETIRED")


class Capture:
    """``_std.build_gold``'s ``on_year`` hook: each year's unknown-share
    bounds of all STIs per place (decision 10), from the race x ethnicity
    response as read: the place's own table, then, where that range
    straddles 20%, the year's joint program (the 10 infections' tables and
    County Summary), after proving the infection identity on every fully
    published cell (``_std.check_parts_identity``)."""

    def __init__(self) -> None:
        self.bounds: list[pl.DataFrame] = []
        self.counties = sorted(_fips())
        # Cells where the STI total was compared with its 10 infections:
        # equal (from _std.STI_PARTS_EXACT_FROM) and at least (before).
        self.identity_cells = {"equal": 0, "at_least": 0}

    def __call__(self, year: int, frames) -> None:
        race_eth = frames["race-eth"]
        summary = frames[_std.COUNTY_SUMMARY_RACE_ETH]
        exact = year >= _std.STI_PARTS_EXACT_FROM
        cells = pl.concat([race_eth, summary.select(race_eth.columns)])
        self.identity_cells["equal" if exact else "at_least"] += (
            _std.check_parts_identity(
                cells, COUNT, _std.STI_TOTAL, _std.STI_CATEGORIES, exact, str(year)
            )
        )
        bounds = _std.unknown_share_bounds(
            race_eth,
            COUNT,
            _std.STI_TOTAL,
            parts=_std.STI_CATEGORIES,
            parts_exact=exact,
            summary=summary,
            counties=self.counties,
        )
        self.bounds.append(
            bounds.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
        )


def mask_unknown_race(
    gold: pl.DataFrame, capture: Capture, manifest: TransformManifest
) -> tuple[pl.DataFrame, dict, list[tuple[int, str | None]]]:
    """Decision 10: the seven race groups' counts and rates NULL in every
    place-year whose unknown share of all STIs is surely above 20%. Returns
    gold, the outcomes (manifest note ``unknown_share_outcomes``) and the
    place-years left unmasked (the contract's race-mask checks list them:
    fewer than the masked)."""
    bounds, skipped = rt.attach_geography(pl.concat(capture.bounds), _fips())
    # Where race_unknown is published, the share is exactly race_unknown / all.
    published = gold.filter(
        (pl.col(INFECTION) == "all")
        & (pl.col("demographic") == rt.RACE_UNKNOWN)
        & pl.col(COUNT).is_not_null()
    ).join(bounds, on=["year", "county_fips"], how="left", nulls_equal=True)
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
        raise ValueError(f"unknown share differs from race_unknown / all: {off.head()}")
    place_years, outcomes = _std.unknown_share_outcomes(bounds)
    gold, over, cells = _std.mask_race_groups(gold, place_years, MASKED_COLUMNS)
    rt.record_unknown_race_mask(manifest, over, cells)
    georgia = (
        bounds.filter(pl.col("county_fips").is_null())
        .sort("year")
        .select("year", pl.col("share_lo").round(4).alias("share"))
    )
    county = bounds.filter(pl.col("county_fips").is_not_null())
    undetermined = county.filter(pl.col("status") == "straddles")
    hidden_total = pl.col("all_count").is_null()
    joint = county.filter(pl.col("bound") == "joint")
    kept = bounds.filter(pl.col("status") != "over").sort("year", "county_fips")
    if kept.height + over.height != bounds.height:
        raise ValueError(f"race mask: {over.height} masked + {kept.height} kept")
    out = {
        "outcomes": outcomes,
        "infection_identity_cells_checked": dict(capture.identity_cells),
        "county_settled_jointly": dict(
            joint.group_by("status").len().sort("status").iter_rows()
        ),
        "county_settled_jointly_place_years": {
            status: [
                [y, c]
                for y, c in joint.filter(pl.col("status") == status)
                .sort("year", "county_fips")
                .select("year", "county_fips")
                .iter_rows()
            ]
            for status in ("over", "within")
        },
        "georgia_share_by_year": dict(georgia.iter_rows()),
        "georgia_masked_years": over.filter(pl.col("county_fips").is_null())[
            "year"
        ].to_list(),
        "county_place_years": county.height,
        "county_masked": int(over["county_fips"].is_not_null().sum()),
        "county_masked_where_total_hidden": county.filter(
            hidden_total & (pl.col("status") == "over")
        ).height,
        "county_measured_from_bounds": county.filter(
            hidden_total | (pl.col("share_lo") != pl.col("share_hi"))
        ).height,
        "county_undetermined_unmasked": undetermined.height,
        "county_undetermined_by_year": dict(
            undetermined.group_by("year").len().sort("year").iter_rows()
        ),
        "cells_masked": {c: sum(v.values()) for c, v in cells.items()},
        "rows_not_georgia_or_a_county": skipped,
        "place_years_unmasked": kept.height,
    }
    manifest.add_note("unknown_share_outcomes", out)
    return gold, out, list(kept.select("year", "county_fips").iter_rows())


def _fips() -> dict[str, str]:
    return rt.county_fips_map(BRONZE_DIR)


def _state_all(gold: pl.DataFrame) -> pl.DataFrame:
    return gold.filter(
        pl.col("county_fips").is_null() & (pl.col(INFECTION) == "all")
    ).select("year", "demographic", COUNT)


def unassigned_facts(manifest: TransformManifest) -> dict:
    """Georgia's cases placed in no county (decision 2), all STIs and all
    groups: Georgia minus OASIS's County Summary (the counties' sum, hidden
    counts included), from the manifest note ``cases_in_no_county``, as a
    range per era of :data:`NO_COUNTY_ERAS`; none from 2015 (checked)."""
    per = {
        int(y): by_cause[_std.STI_TOTAL]
        for y, by_cause in manifest.notes["cases_in_no_county"].items()
    }
    late = {y: n for y, n in per.items() if y > NO_COUNTY_ERAS[-1][1]}
    if min(per.values()) < 0 or any(late.values()):
        raise ValueError(f"cases in no county: {per}; update NO_COUNTY_ERAS")
    eras = []
    for first, last in NO_COUNTY_ERAS:
        values = [per[y] for y in range(first, last + 1)]
        eras.append([first, last, min(values), max(values)])
    return {"no_county_by_year": per, "no_county_eras": eras}


def check_no_population_mask(
    gold: pl.DataFrame, manifest: TransformManifest
) -> dict[str, int]:
    """Decision 5: the manifest's masked-value totals (what null_meaning
    quotes) are exactly the gold rows with no population and no cases, all
    without a rate. Run before the other masks, which NULL some of those
    counts."""
    masked = rt.no_population_masked(manifest, MEASURES)
    no_pop = gold.filter((pl.col(POPULATION) == 0) & (pl.col(COUNT) == 0))
    left = no_pop.filter(pl.col(KEY_METRIC).is_not_null() | pl.col(CRUDE).is_not_null())
    if left.height or set(masked.values()) != {no_pop.height}:
        raise ValueError(
            f"no-population mask: manifest {masked}, gold {no_pop.height} rows "
            f"({left.height} still with a rate)"
        )
    return masked


def race_unknown_facts(gold: pl.DataFrame) -> dict[str, int]:
    """race_unknown rows NULL by ``_std``'s rule (decision 4; the race mask
    never touches race_unknown), and the county values of 1-4 the looser
    rule gives (OASIS's own table gives each)."""
    rows = gold.filter(pl.col("demographic") == rt.RACE_UNKNOWN)
    county = rows.filter(pl.col("county_fips").is_not_null())
    return {
        "null_rows": rows[COUNT].null_count(),
        "county_published": county[COUNT].drop_nulls().len(),
        "county_1_to_4": county.filter(pl.col(COUNT).is_between(1, 4)).height,
    }


def check_count_nulls(
    gold: pl.DataFrame,
    manifest: TransformManifest,
    codes: dict[str, dict[str, int]],
    race_unknown_null: int,
) -> None:
    """The parts the count's ``null_meaning`` quotes (OASIS's codes, the
    race_unknown rule, the race mask) add up to its NULLs in gold."""
    masked = _std.masked_count(manifest, COUNT, rt.UNKNOWN_RACE_REASON)
    parts = sum(codes[COUNT].values()) + race_unknown_null + masked
    if parts != gold[COUNT].null_count():
        raise ValueError(
            f"{COUNT} null_meaning parts {parts:,} != {gold[COUNT].null_count():,} "
            "NULLs in gold"
        )


def unrecorded_populations() -> dict[str, dict[int, int]]:
    """Decision 7's evidence: Georgia's population of each unrecorded group
    in its dropped years (OASIS's population module)."""
    out: dict[str, dict[int, int]] = {d: {} for d in _std.UNRECORDED}
    for year in sorted({y for years in _std.UNRECORDED.values() for y in years}):
        pop, _ = rt.read_population(year, {})
        georgia = dict(
            pop.filter(pl.col(rt.GEO) == rt.STATE)
            .select("demographic", POPULATION)
            .iter_rows()
        )
        for demo, years in _std.UNRECORDED.items():
            if year in years:
                out[demo][year] = int(georgia[demo])
    return out


def _spike_later(gold: pl.DataFrame) -> list[int]:
    """:data:`SPIKE`'s county, all STIs, in :data:`SPIKE_LATER`: the range
    its spike year is compared with (checked to be at most a fifth of it)."""
    first, last = SPIKE_LATER
    later = gold.filter(
        (pl.col("county_fips") == SPIKE["county_fips"])
        & (pl.col("demographic") == "all")
        & (pl.col(INFECTION) == "all")
        & pl.col("year").is_between(first, last)
    )[COUNT]
    if later.len() != last - first + 1 or later.max() * 5 > SPIKE[COUNT]:
        raise ValueError(f"{SPIKE['name']} {SPIKE_LATER}: {later.to_list()}")
    return [int(later.min()), int(later.max())]


def facts(
    gold: pl.DataFrame,
    manifest: TransformManifest,
    no_population: dict[str, int],
    race_unknown: dict[str, int],
    mask: dict,
    drops: dict[str, int],
) -> dict:
    """Data-derived figures the prose quotes, checked and put on the manifest
    (pins are checked before the race mask, in main)."""
    state = _state_all(gold)
    wide = state.pivot(on="demographic", index="year", values=COUNT).sort("year")
    unknown_share = wide.select(
        "year", share=pl.col(rt.RACE_UNKNOWN) / pl.col("all")
    ).sort("share")
    unknown_sex = pl.col("all") - pl.col("male") - pl.col("female")
    sex_short = wide.select("year", short=unknown_sex / pl.col("all"))
    cats = (
        gold.filter(pl.col("county_fips").is_null() & (pl.col("demographic") == "all"))
        .group_by("year")
        .agg(
            total=pl.col(COUNT).filter(pl.col(INFECTION) == "all").first(),
            parts=pl.col(COUNT).filter(pl.col(INFECTION) != "all").fill_null(0).sum(),
        )
        .with_columns(gap=pl.col("total") - pl.col("parts"))
        .sort("year")
    )
    if cats.filter((pl.col("year") >= 2015) & (pl.col("gap") != 0)).height:
        raise ValueError(f"infections differ from all from 2015: {cats}")
    gap = cats.filter(pl.col("year") < 2015).sort("gap", descending=True).row(0)
    # race_unknown has no rate at all, so it is left out of the count of
    # rows with a published case and no age-adjusted rate (the prose says so
    # and gives the count with it too).
    with_unknown = gold.filter(pl.col(COUNT) > 0)
    published = with_unknown.filter(pl.col("demographic") != rt.RACE_UNKNOWN)
    top = gold.sort(KEY_METRIC, descending=True, nulls_last=True).row(0, named=True)
    if unknown_share["share"].null_count():
        raise ValueError(f"Georgia race_unknown missing in a year: {unknown_share}")
    lo, hi = unknown_share.row(0), unknown_share.row(-1)
    out = {
        "race_unknown_share_min": [lo[0], round(lo[1], 4)],
        "race_unknown_share_max": [hi[0], round(hi[1], 4)],
        "unknown_sex_share_max": round(sex_short["short"].max(), 4),
        "unknown_sex_share_min": round(sex_short["short"].min(), 4),
        "all_minus_infections_max_before_2015": [gap[0], gap[3]],
        "nonzero_rows": published.height,
        "nonzero_rows_with_race_unknown": with_unknown.height,
        "nonzero_rows_without_key_metric": published[KEY_METRIC].null_count(),
        "state_rows_1_to_4": published.filter(
            pl.col("county_fips").is_null() & (pl.col(COUNT) < 5)
        ).height,
        "race_unknown_null_rows": race_unknown["null_rows"],
        "race_unknown_county_published": race_unknown["county_published"],
        "race_unknown_county_1_to_4": race_unknown["county_1_to_4"],
        "race_mask": mask,
        "rows_dropped": drops,
        "unrecorded_group_population_georgia": unrecorded_populations(),
        "no_population_masked": no_population,
        "spike_later_range": _spike_later(gold),
        "highest_key_metric": {
            k: top[k]
            for k in ("year", "county_fips", "demographic", INFECTION)
            + (KEY_METRIC, COUNT, POPULATION)
        },
        **unassigned_facts(manifest),
    }
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 5. Contract prose
# =============================================================================

TITLE = "Sexually Transmitted Infections"
SUMMARY = (
    "New chlamydia, gonorrhea, syphilis and other STI cases and rates by "
    f"county, race and ethnicity, and sex, Georgia, {YEARS_TEXT} (DPH OASIS)."
)

INFECTION_GLOSS = {
    "chancroid": "chancroid (OASIS shows no case in any year)",
    "lymphogranuloma_venereum": "lymphogranuloma venereum (LGV)",
    "primary_syphilis": "primary syphilis",
    "secondary_syphilis": "secondary syphilis",
    "early_non_primary_non_secondary_syphilis": (
        "early non-primary non-secondary syphilis (early latent)"
    ),
    "late_latent_syphilis": (
        "late latent syphilis, which includes unknown-latency syphilis from 2014"
    ),
    "unknown_latency_syphilis": "unknown-latency syphilis, until 2013",
    "neurosyphilis": "neurosyphilis, until 2005",
}


def description_text() -> str:
    return (
        "New cases of sexually transmitted infections (STIs) among Georgia "
        "residents, from laboratory reports to DPH's notifiable disease "
        "surveillance system (SendSS), by "
        "county of residence: chlamydia, gonorrhea, the syphilis stages "
        "(primary, secondary, early non-primary non-secondary, late latent, "
        "and until their retirement unknown latency and neurosyphilis), "
        "chancroid and lymphogranuloma venereum, plus their total (all STIs "
        "except congenital syphilis, which is its own topic, "
        "congenital_syphilis). Georgia and each of its 159 counties, "
        f"{YEARS_TEXT}, overall, by race and ethnicity and by sex: the "
        "age-adjusted case rate per 100,000 residents (key metric), the crude "
        "case rate per 100,000, the number of cases and the population, as "
        "Georgia DPH's OASIS publishes them. A person can count more than once."
    )


def _no_county_text(eras: list[list[int]]) -> str:
    parts = []
    for first, last, lo, hi in eras:
        span = f"{first}" if first == last else f"{first}-{last}"
        count = f"{lo:,}" if lo == hi else f"{lo:,}-{hi:,}"
        parts.append(
            f"{count} in {span}" if first == last else f"{count} a year in {span}"
        )
    return ", ".join(parts[:-1]) + f" and {parts[-1]}"


def _pct_runs(shares: dict[int, float]) -> str:
    """Georgia's unknown share by year as runs: a new run where the share
    crosses the mask's threshold or moves 15 points in a year ("41-53% in
    2000-2018, 22% in 2019-2020 and 16-18% in 2021-2023")."""
    over = rt.UNKNOWN_RACE_SHARE_MAX
    runs: list[list[int]] = []
    for year in sorted(shares):
        prev = runs[-1][-1] if runs else None
        if (
            prev == year - 1
            and (shares[prev] > over) == (shares[year] > over)
            and abs(shares[year] - shares[prev]) < 0.15
        ):
            runs[-1].append(year)
        else:
            runs.append([year])
    parts = []
    for run in runs:
        values = [shares[y] for y in run]
        lo, hi = round(min(values) * 100), round(max(values) * 100)
        pct = f"{lo}%" if lo == hi else f"{lo}-{hi}%"
        span = str(run[0]) if len(run) == 1 else f"{run[0]}-{run[-1]}"
        parts.append(f"{pct} in {span}")
    return ", ".join(parts[:-1]) + f" and {parts[-1]}" if len(parts) > 1 else parts[0]


def _small_groups_text() -> str:
    """The 2021-2023 small-group caveat, from :data:`SMALL_GROUPS_2021_2023`
    (pinned before and after the race mask)."""

    def run(counts: tuple[int, ...]) -> str:
        return ", ".join(f"{n:,}" for n in counts[:-1]) + f" and {counts[-1]:,}"

    groups = [d for d in SMALL_GROUPS_2021_2023 if d != "all"]
    listed = ", ".join(f"{d} {run(SMALL_GROUPS_2021_2023[d])}" for d in groups)
    return (
        "Georgia's smallest race groups fall across 2021-2023, the only years "
        f"its race rows are served ({listed} cases), while all STIs hold "
        f"steady ({run(SMALL_GROUPS_2021_2023['all'])}): probably a recording "
        "change (our reading), so don't read them as trends."
    )


def _spike_text(f: dict) -> str:
    """:data:`SPIKE`'s caveat (pinned; the later range from ``facts``)."""
    lo, hi = f["spike_later_range"]
    first, last = SPIKE_LATER
    top = f["highest_key_metric"]
    holds = (top["county_fips"], top["year"]) == (SPIKE["county_fips"], SPIKE["year"])
    highest = (
        f" (its {top['demographic']} rate is the highest {KEY_METRIC} here)"
        if holds
        else ""
    )
    return (
        f"{SPIKE['name']} County's {SPIKE['year']} count, {SPIKE[COUNT]:,} STI "
        f"cases, is about five times its {first}-{last} counts ({lo:,}-{hi:,}) "
        "while Georgia's total barely moves, and OASIS does not explain it: "
        f"read {SPIKE['name']} {SPIKE['year']} with caution{highest}."
    )


def _highest_note(top: dict) -> str:
    """What the description says of the highest key metric."""
    if (top["county_fips"], top["year"]) == (SPIKE["county_fips"], SPIKE["year"]):
        return f": {SPIKE['name']}'s {SPIKE['year']} spike (see limitations)"
    if top[POPULATION] < 1_000:
        return ": a small group's rate"
    raise ValueError(f"highest key metric {top}: re-word its description")


def _pop_range(by_year: dict) -> str:
    """``{2000: 3492, ...}`` -> ``"3,492-4,924"`` (OASIS's population)."""
    return f"{min(by_year.values()):,}-{max(by_year.values()):,}"


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut,
    checked in ``emit_contract``)."""
    lo_year, lo = f["race_unknown_share_min"]
    hi_year, hi = f["race_unknown_share_max"]
    gap_year, gap = f["all_minus_infections_max_before_2015"]
    late13, late14 = STAGE_2014["late_latent_syphilis"]
    last_no_county = NO_COUNTY_ERAS[-1][1]
    mask = f["race_mask"]
    pops = f["unrecorded_group_population_georgia"]
    georgia_shares = {int(y): v for y, v in mask["georgia_share_by_year"].items()}
    first_kept = mask["georgia_masked_years"][-1] + 1
    black = RACE_2019["black"][1] / RACE_2019["black"][0] - 1
    all_cases = RACE_2019["all"][1] / RACE_2019["all"][0] - 1
    head = (
        f"New STI cases by county of residence, {YEARS_TEXT} (a person can count "
        "more than once; congenital syphilis is its own topic). OASIS hides "
        "county counts of 1-4 and groups under 100 residents (NULL). Where "
        "race or ethnicity is unknown for over 20% of a place-year's cases, "
        "race-group counts and rates are NULL (our mask): Georgia's race "
        f"series starts in {first_kept}. Georgia's row has cases placed in no "
        f"county until {last_no_county}. Reporting breaks: 2016 (Grady "
        "Memorial), 2019 (race recording), 2020 (COVID-19)."
    )
    return (
        f"{head} {rt.AGE_ADJUSTED_SENTENCE} CDC's national STI rates are crude "
        f"rates: compare them with {CRUDE}. {_std.CASES_SENTENCE} "
        f"{_std.SUPPRESSION_SENTENCE} {rt.NO_POPULATION_SENTENCE} "
        f"{f['nonzero_rows_without_key_metric']:,} of the "
        f"{f['nonzero_rows']:,} rows with a published case outside race_unknown "
        f"({f['nonzero_rows_with_race_unknown']:,} with it; race_unknown has no "
        f"rate) have no age-adjusted rate: {f['state_rows_1_to_4']:,} are "
        "Georgia rows with 1-4 cases, the rest groups with an age group of no "
        "residents. "
        f"{rt.UNKNOWN_RACE_SENTENCE.format(events='cases')} The share is "
        "measured on all STIs (infection = 'all') and the mask covers every "
        "infection of that place and year. Georgia's share was "
        f"{_pct_runs(georgia_shares)}. Where a county's race_unknown is NULL "
        "(below), the share is bounded on OASIS's whole race x ethnicity table "
        "of the county (a hidden count is 1-4, or at least 1 for a group under "
        "100 residents) and, where that leaves it open, on all of OASIS's "
        "tables of the year together (each infection's table, all STIs never "
        "below the infections' sum and equal to it from "
        f"{_std.STI_PARTS_EXACT_FROM}, and OASIS's county total equal to the "
        "counties' sum); the mask applies where the share is surely over 20%, "
        f"including {mask['county_masked_where_total_hidden']:,} county-years "
        "whose total OASIS hides and "
        f"{mask['county_settled_jointly'].get('over', 0):,} settled only by the "
        "joint tables; "
        f"{mask['county_undetermined_unmasked']:,} county-years whose range "
        "still straddles 20% are left unmasked. "
        f"{_std.RACE_SENTENCE} race_unknown is {lo:.0%} ({lo_year}) to "
        f"{hi:.0%} ({hi_year}) of Georgia's cases a year; it fell from "
        f"{RACE_2019['race_unknown'][0]:,} in 2018 to "
        f"{RACE_2019['race_unknown'][1]:,} in 2019 while OASIS's black cases "
        f"rose {black:.0%} and all cases {all_cases:.0%}, a recording change "
        f"(our reading). race_unknown is NULL on {f['race_unknown_null_rows']:,} "
        "rows, where OASIS hides a count it subtracts, and published on "
        f"{f['race_unknown_county_published']:,} county rows, "
        f"{f['race_unknown_county_1_to_4']:,} of them 1-4. "
        f"{_small_groups_text()} pacific_islander "
        "has no rows in 2000-2007 and multiracial none in 2000-2007 and 2009: "
        "OASIS shows no case of any STI for them anywhere those years "
        f"(multiracial: {FIRST_RECORDED['multiracial'][1]} in 2008, 37 in "
        f"2010), though {_pop_range(pops['pacific_islander'])} non-Hispanic "
        f"Georgians were Pacific Islander and {_pop_range(pops['multiracial'])} "
        "multiracial in those years, so the groups were not recorded on case "
        "reports (our reading). "
        f"{_std.UNKNOWN_SEX_SENTENCE} They are at most "
        f"{f['unknown_sex_share_max']:.1%} of Georgia's cases a year. Georgia's "
        "row includes cases OASIS placed in no county (Georgia minus OASIS's "
        f"total of its counties, all STIs): {_no_county_text(f['no_county_eras'])}"
        f", none from {last_no_county + 1}, so counties don't add up to it. "
        f"{_std.GEOCODING_SENTENCE} {_spike_text(f)} "
        f"{_std.GRADY_SENTENCE} Gonorrhea went from {GRADY['gonorrhea'][0]:,} "
        f"in 2015 to {GRADY['gonorrhea'][1]:,} in 2016, chlamydia from "
        f"{GRADY['chlamydia'][0]:,} to {GRADY['chlamydia'][1]:,}. Chlamydia "
        f"fell from {COVID[2019]:,} in 2019 to {COVID[2020]:,} in 2020 and "
        f"returned to {COVID[2021]:,} in 2021, probably less testing during "
        "COVID-19 (our reading). Since 2014 OASIS counts unknown-latency "
        "syphilis inside late latency (late_latent_syphilis "
        f"{late13:,} in 2013, {late14:,} in 2014), and neurosyphilis shows 0 "
        f"everywhere from 2006 ({NEURO[2004]} cases in 2004, {NEURO[2005]} in "
        "2005; undocumented): unknown_latency_syphilis has no rows from 2014 "
        "and neurosyphilis none from 2006 (categories no longer used), and "
        "late_latent_syphilis is no trend across 2013-2014. The infections "
        "never overlap and add up to all from 2015; before, all exceeds them "
        f"by up to {gap} cases ({gap_year}, Georgia), cases in no listed "
        "category. Chancroid has no case in any year. Not served: age (cut "
        "platform-wide), unknown sex, and congenital syphilis (its rate divides "
        f"by live births). {EXPECTED_YEARS[-1]} is the newest year OASIS's STD "
        "module offers. tract_geoid is always NULL."
    )


# What Data Talk must read of limitations (its 500-character cut).
LIMITATIONS_CUT_NEEDLES = [
    "1-4",
    "over 20%",
    "race series starts in",
    "no county",
    "Reporting breaks",
]


USAGE = (
    f"Compare counties, race groups or sexes, or follow a place over time, with "
    f"{KEY_METRIC}: it removes differences in age mix, and never adds or "
    "averages across rows. To combine several places or groups, add the "
    "counts over rows whose count is published: "
    f"SUM({COUNT}) * 100000 / SUM({POPULATION}) is their crude case rate "
    "(pooled_rates). Never compute it for a single row: where OASIS withholds "
    "a rate (1-4 cases), that would rebuild what OASIS withholds. A NULL count "
    "is OASIS's suppression (1-4 "
    "cases in a county, or a group under 100 residents), race_unknown's rule, "
    "or, on a race group, our race mask, which can hide a 0: a sum over places "
    f"with NULL counts is a lower bound. {POPULATION} repeats on every "
    "infection row: never sum it across "
    "infections. Pin demographic = 'all' and infection = 'all' for totals; "
    "the infections never overlap, so they can be added (cases, not people). "
    "Compare with CDC's national STI rates through the crude rate. Read "
    "directly with DuckDB over Parquet."
)


def column_specs(codes: dict[str, dict[str, int]], f: dict, manifest) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    infection_values = ", ".join(
        f"{c} ({INFECTION_GLOSS[c]})" if c in INFECTION_GLOSS else c for c in CATEGORIES
    )
    top = f["highest_key_metric"]
    no_pop = f["no_population_masked"]
    race_masked = {
        col: _std.masked_count(manifest, col, rt.UNKNOWN_RACE_REASON)
        for col in MASKED_COLUMNS
    }
    mask_text = (
        " Also NULL: the seven race groups' rates where race or ethnicity is "
        "unknown for more than 20% of the place-year's cases (our mask, "
        "{n:,} rows; see limitations)."
    )

    def _rate_null(col: str, adjusted: bool) -> str:
        text = rt.rate_null_meaning(
            codes[col],
            adjusted=adjusted,
            residual=None,
            event="cases",
            no_population=no_pop[col],
        )
        return text + mask_text.format(n=race_masked[col])

    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2023,
            "description": (
                f"Calendar year OASIS assigns the case, {YEARS_TEXT} (OASIS does "
                "not say whether it is the year of diagnosis or of report)."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit FIPS of the case's county of residence (FK to the "
                "counties dimension); NULL on Georgia's statewide row, which "
                "also counts cases placed in no county."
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
                "Other Pacific Islander) and multiracial, plus race_unknown "
                "(our calculation: all minus those seven; NULL wherever OASIS "
                "hides a count it subtracts); gender male and female (cases of "
                "unknown sex are in all only). The race groups add up to all "
                "where every count is published; their counts and rates are "
                "NULL where race or ethnicity is unknown for more than 20% of "
                "the place-year's cases (our mask). pacific_islander has no rows "
                "in 2000-2007, multiracial none in 2000-2007 and 2009 (not "
                "recorded on case reports)."
            ),
        },
        {
            "name": INFECTION,
            "type": "string",
            "nullable": False,
            "example": "chlamydia",
            "validValues": ["all", *CATEGORIES],
            "short_description": "Sexually transmitted infection",
            "description": (
                f"The infection, as OASIS lists it: {infection_values}. Plus "
                "all (every STI case except congenital syphilis: OASIS's 'All "
                "STD Except Congenital Syphilis'). The infections never overlap; "
                "they add up to all from 2015 and fall up to "
                f"{f['all_minus_infections_max_before_2015'][1]} cases short of "
                "it a year before. unknown_latency_syphilis has no rows from "
                "2014 and neurosyphilis none from 2006 (categories OASIS stopped "
                f"using). ICD codes: {_std.DEFINITIONS_URL}."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "short_description": "STI cases per 100,000 residents, adjusted for age",
            "null_meaning": _rate_null(KEY_METRIC, True),
            "description": (
                "OASIS's age-adjusted case rate per 100,000 residents of the "
                "place and group (weighted by the year 2000 U.S. standard "
                "million): the fair comparison across places, groups and years "
                "with different age mixes. Never add or average it across rows. "
                "0 where the group had no cases. Georgia 2023, all STIs: "
                f"{GA_2023[KEY_METRIC]:,}. The highest, {top[KEY_METRIC]:,.1f} "
                f"({top[INFECTION]}, {top['demographic']}, county "
                f"{top['county_fips']}, {top['year']}: {top[COUNT]:,} cases), is "
                f"preserved as published{_highest_note(top)}."
            ),
        },
        {
            "name": CRUDE,
            "type": "float64",
            "unit": "rate_per_population",
            "null_meaning": _rate_null(CRUDE, False),
            "description": (
                "OASIS's crude case rate: cases per 100,000 residents of the "
                f"place and group ({COUNT} / {POPULATION} x 100,000), the rate "
                "CDC publishes nationally. Combine several places or groups as "
                f"SUM({COUNT}) * 100000 / SUM({POPULATION}) over rows with a "
                "published count, never for a single row (a withheld rate stays "
                "withheld). 0 where the group had no cases. Georgia 2023, "
                f"all STIs: {GA_2023[CRUDE]}."
            ),
        },
        {
            "name": COUNT,
            "type": "int64",
            "unit": "count",
            "null_meaning": _std.count_null_meaning(
                codes[COUNT],
                race_unknown_null=f["race_unknown_null_rows"],
                masks=[
                    (
                        "the seven race groups' counts where race or ethnicity "
                        "is unknown for more than 20% of the place-year's cases "
                        "(where a count is hidden, surely so on OASIS's whole race "
                        "x ethnicity table; it can hide a published 0; see "
                        "limitations)",
                        race_masked[COUNT],
                    ),
                ],
            ),
            "description": (
                "New cases (incidence) of the infection among residents of the "
                "place and group; a person diagnosed twice, or with two "
                "infections, counts each time. OASIS never publishes a county "
                "count of 1-4. NULL is OASIS's suppression (never a hidden 0), "
                "race_unknown's rule, or on a race group our race mask, which "
                "can hide a 0 (see null_meaning). race_unknown is our "
                "subtraction from OASIS's counts. Georgia 2023, all STIs: "
                f"{GA_2023[COUNT]:,}."
            ),
        },
        {
            "name": POPULATION,
            "type": "int64",
            "unit": "count",
            "null_meaning": (
                "NULL only on race_unknown rows: OASIS has no population for "
                "unknown race or ethnicity."
            ),
            "description": (
                "OASIS's population of the place and group (all ages; OASIS's "
                "population module), the crude rate's denominator. The same on "
                "every infection row of a place and group, so never sum it "
                "across infections. 0 for a group with no residents in the "
                "place, whose rates are then NULL."
            ),
        },
    ]


# =============================================================================
# 6. Quality checks (§15b)
# =============================================================================

_RATES = f"({CRUDE} IS NOT NULL OR {KEY_METRIC} IS NOT NULL)"
_RETIRED_SQL = " OR ".join(
    f"(infection = '{i}' AND year >= {y})" for i, y in RETIRED.items()
)
_UNRECORDED_SQL = " OR ".join(
    f"(demographic = '{d}' AND year IN ({', '.join(str(y) for y in years)}))"
    for d, years in _std.UNRECORDED.items()
)
_UNRECORDED_YEARS = ", ".join(
    str(y) for y in sorted({y for ys in _std.UNRECORDED.values() for y in ys})
)
_KNOWN_SQL = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
# Categories present from 2015 (the retired stages are dropped by then).
_CATEGORIES_FROM_2015 = NUM_CATEGORIES - sum(
    first <= 2015 for first in RETIRED.values()
)


def _sum_check(name: str, parts: list[str], description: str, *, exact: bool) -> dict:
    """Cases of ``parts`` (demographics) vs the ``all`` row: never above it,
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
            "SELECT COUNT(*) FROM (SELECT year, county_fips, infection, "
            f"MAX(CASE WHEN demographic = 'all' THEN {COUNT} END) AS total, "
            f"SUM(CASE WHEN demographic IN ({in_list}) THEN {COUNT} END) AS parts, "
            f"COUNT(CASE WHEN demographic IN ({in_list}) THEN 1 END) AS n, "
            f"COUNT(CASE WHEN demographic IN ({in_list}) AND {COUNT} IS NULL "
            "THEN 1 END) AS nulls FROM {object} GROUP BY year, county_fips, "
            f"infection) WHERE total IS NOT NULL AND {cond}"
        ),
        "mustBe": 0,
    }


def _population_partition_check(name: str, parts: list[str], description: str):
    in_list = ", ".join(f"'{p}'" for p in parts)
    return {
        "name": name,
        "description": description,
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, county_fips, infection, "
            f"MAX(CASE WHEN demographic = 'all' THEN {POPULATION} END) AS total, "
            f"SUM(CASE WHEN demographic IN ({in_list}) THEN {POPULATION} END) "
            "AS parts FROM {object} GROUP BY year, county_fips, infection) "
            "WHERE total IS NULL OR parts IS NULL OR parts > total OR "
            f"(total <> parts AND year NOT IN ({_UNRECORDED_YEARS}))"
        ),
        "mustBe": 0,
    }


def race_mask_list_checks(kept: list[tuple[int, str | None]]) -> list[dict]:
    """Decision 10 both ways on gold. The share is measured on OASIS's whole
    tables (the bounds, the joint program), which gold does not hold, so the
    run lists the place-years it left unmasked (fewer than the masked) and
    every other place-year is masked. A NULL outside the mask is OASIS's,
    so it is 1-4 cases in a county where the group has 100 or more
    residents (``-7``; ``-6`` needs fewer): the third check bounds it with
    the infections' identity, which catches a NULL race_unknown cannot."""
    groups = ", ".join(f"'{g}'" for g in rt.KNOWN_RACE_GROUPS)
    join = (
        f"FROM {{object}} f LEFT JOIN {_std.place_years_sql(kept)} ON "
        f"{_std.LISTED_JOIN}"
    )
    is_all = f"f.{INFECTION} = 'all'"
    hidden_bound = {
        "name": "race_group_counts_hidden_outside_the_mask_are_1_to_4",
        "description": (
            "Outside the race mask a race group's count is NULL only where "
            "OASIS hides it: 1-4 cases in a county where the group has 100 or "
            "more residents, or any count of a group under 100. So, per place, "
            "year and group (100 or more residents): the infections' published "
            "cases plus one per hidden infection never exceed all's; where all "
            "is hidden (a county) they are at most 4; from 2015, when the "
            "infections add up to all, all exceeds the published infections by "
            "at most 4 per hidden one; and Georgia's are never hidden."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM (SELECT f.year, f.county_fips, f.demographic, "
            f"MAX(CASE WHEN {is_all} THEN f.{COUNT} END) AS a, "
            f"COUNT(CASE WHEN {is_all} AND f.{COUNT} IS NULL THEN 1 END) AS a_hidden, "
            f"COALESCE(SUM(CASE WHEN NOT {is_all} THEN f.{COUNT} END), 0) AS s, "
            f"COUNT(CASE WHEN NOT {is_all} AND f.{COUNT} IS NULL THEN 1 END) AS h, "
            f"MAX(f.{POPULATION}) AS p {join} WHERE f.demographic IN ({groups}) "
            "AND m.y IS NOT NULL GROUP BY f.year, f.county_fips, f.demographic) "
            "WHERE (a IS NOT NULL AND s + h > a) OR (p >= 100 AND ("
            "(county_fips IS NULL AND (a_hidden > 0 OR h > 0)) OR "
            "(county_fips IS NOT NULL AND ((a IS NULL AND s + h > 4) OR "
            f"(a IS NOT NULL AND year >= {_std.STI_PARTS_EXACT_FROM} AND "
            "a > s + 4 * h)))))"
        ),
        "mustBe": 0,
    }
    return [
        *_std.race_mask_checks(
            kept,
            listed="kept",
            columns=MASKED_COLUMNS,
            count=COUNT,
            keys=[INFECTION],
            names=(
                "race_groups_null_in_every_masked_place_year",
                "race_group_counts_null_elsewhere_only_where_oasis_hides_one",
            ),
            descriptions=(
                "No race group's count or rate in a place-year the race mask "
                "covers: every place-year except the "
                f"{len(kept):,} listed here (Georgia as '{_std.STATE_KEY}'), whose "
                "unknown share of all STIs is at most 20% or not surely above it "
                "(the run measures it on OASIS's whole tables, which gold does "
                "not hold).",
                "Outside the race mask, a race group's count is NULL only where "
                "OASIS hides it (1-4 cases in a county, or a group under 100 "
                "residents): race_unknown, which subtracts it, is then NULL on the "
                "same place, year and infection.",
            ),
        ),
        hidden_bound,
    ]


def quality_checks(kept: list[tuple[int, str | None]]) -> list[dict]:
    known = list(rt.KNOWN_RACE_GROUPS)
    return [
        {
            "name": "crude_rate_is_cases_over_population",
            "description": (
                f"{CRUDE} = {COUNT} / {POPULATION} x 100,000 wherever published "
                "(the pooled_rates declaration); a published crude rate always "
                "has a published count."
            ),
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {CRUDE} IS NOT NULL AND "
                f"({COUNT} IS NULL OR {POPULATION} IS NULL OR {POPULATION} <= 0 OR "
                f"ABS({CRUDE} - {COUNT} * 100000.0 / {POPULATION}) > "
                f"1e-6 * GREATEST(1, {CRUDE}))"
            ),
            "mustBe": 0,
        },
        {
            "name": "rates_withheld_on_1_to_4_cases",
            "description": "OASIS withholds rates on 1-4 cases: both rates NULL.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} BETWEEN 1 AND 4 "
                f"AND {_RATES}"
            ),
            "mustBe": 0,
        },
        {
            "name": "no_rate_where_count_hidden",
            "description": "A hidden (NULL) count has no rate either.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} IS NULL AND {_RATES}"
            ),
            "mustBe": 0,
        },
        {
            "name": "age_adjusted_rate_only_beside_crude_rate",
            "description": f"{KEY_METRIC} is published only where {CRUDE} is.",
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NOT NULL "
                f"AND {CRUDE} IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "zero_cases_zero_rates",
            "description": (
                "A group with no cases has rates of 0 where published; NULL "
                "where it has no residents (no_rate_without_population) or "
                "OASIS gives no age-adjusted rate."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {COUNT} = 0 AND "
                f"(COALESCE({CRUDE}, 0) <> 0 OR COALESCE({KEY_METRIC}, 0) <> 0)"
            ),
            "mustBe": 0,
        },
        rt.no_population_check(MEASURES),
        {
            "name": "no_county_count_of_1_to_4",
            "description": (
                "OASIS never publishes a county count of 1-4 (NULL here). "
                "race_unknown can be 1-4: it is given wherever the counts it "
                "subtracts are published, and OASIS's own table gives the same "
                "figure."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL AND "
                f"demographic <> 'race_unknown' AND {COUNT} BETWEEN 1 AND 4"
            ),
            "mustBe": 0,
        },
        {
            "name": "georgia_counts_published",
            "description": (
                "Georgia's all, male and female counts are always published."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NULL AND "
                f"demographic IN ('all', 'male', 'female') AND {COUNT} IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "georgia_race_counts_null_only_where_masked",
            "description": (
                "Georgia's race-group counts are NULL only in years whose "
                "unknown share of all STIs is above 20% (the race mask)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} f JOIN (SELECT year, "
                f"MAX(CASE WHEN demographic = 'all' THEN {COUNT} END) AS t_all, "
                f"MAX(CASE WHEN demographic = 'race_unknown' THEN {COUNT} END) "
                "AS t_unknown FROM {object} WHERE county_fips IS NULL AND "
                "infection = 'all' GROUP BY year) t ON f.year = t.year WHERE "
                f"f.county_fips IS NULL AND f.demographic IN ({_KNOWN_SQL}) AND "
                f"f.{COUNT} IS NULL AND NOT (t.t_unknown > "
                f"{rt.UNKNOWN_RACE_SHARE_MAX} * t.t_all)"
            ),
            "mustBe": 0,
        },
        rt.unknown_race_check(COUNT, MASKED_COLUMNS, total_where="infection = 'all'"),
        *race_mask_list_checks(kept),
        {
            "name": "retired_stages_dropped",
            "description": (
                "unknown_latency_syphilis has no rows from 2014 and "
                "neurosyphilis none from 2006 (categories OASIS stopped using)."
            ),
            "dimension": "consistency",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {_RETIRED_SQL}",
            "mustBe": 0,
        },
        {
            "name": "unrecorded_race_groups_dropped",
            "description": (
                "pacific_islander has no rows in 2000-2007 and multiracial none "
                "in 2000-2007 and 2009 (not recorded on case reports)."
            ),
            "dimension": "consistency",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {_UNRECORDED_SQL}",
            "mustBe": 0,
        },
        {
            "name": "race_unknown_has_no_population_or_rate",
            "description": "race_unknown is a count only: no population, no rate.",
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE demographic = 'race_unknown' "
                f"AND ({POPULATION} IS NOT NULL OR {_RATES})"
            ),
            "mustBe": 0,
        },
        {
            "name": "population_present_except_race_unknown",
            "description": f"Every row but race_unknown carries {POPULATION}.",
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE demographic <> "
                f"'race_unknown' AND {POPULATION} IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "population_same_on_every_infection",
            "description": (
                f"{POPULATION} is the place and group's, the same on every infection."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, "
                f"COUNT(DISTINCT {POPULATION}) AS n FROM {{object}} "
                "GROUP BY year, county_fips, demographic) WHERE n > 1"
            ),
            "mustBe": 0,
        },
        {
            "name": "infections_never_exceed_all",
            "description": (
                f"The {NUM_CATEGORIES} infections' published cases add to no "
                "more than infection = 'all' (they never overlap)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, "
                f"MAX(CASE WHEN infection = 'all' THEN {COUNT} END) AS total, "
                f"SUM(CASE WHEN infection <> 'all' THEN {COUNT} END) AS parts "
                "FROM {object} GROUP BY year, county_fips, demographic) "
                "WHERE total IS NOT NULL AND COALESCE(parts, 0) > total"
            ),
            "mustBe": 0,
        },
        {
            "name": "infections_add_to_all_from_2015",
            "description": (
                f"From 2015 the {_CATEGORIES_FROM_2015} infections still listed "
                "add up to all wherever every count is published."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic, "
                f"MAX(CASE WHEN infection = 'all' THEN {COUNT} END) AS total, "
                f"SUM(CASE WHEN infection <> 'all' THEN {COUNT} END) AS parts, "
                f"COUNT(CASE WHEN infection <> 'all' AND {COUNT} IS NULL "
                "THEN 1 END) AS nulls, "
                "COUNT(CASE WHEN infection <> 'all' THEN 1 END) AS n "
                "FROM {object} WHERE year >= 2015 "
                "GROUP BY year, county_fips, demographic) "
                "WHERE total IS NOT NULL AND nulls = 0 AND "
                f"(n <> {_CATEGORIES_FROM_2015} OR parts <> total)"
            ),
            "mustBe": 0,
        },
        _sum_check(
            "race_groups_add_to_all",
            [*known, rt.RACE_UNKNOWN],
            "The seven race groups plus race_unknown add up to all wherever all "
            "eight are published.",
            exact=True,
        ),
        _sum_check(
            "race_groups_never_exceed_all",
            [*known, rt.RACE_UNKNOWN],
            "The race groups' published cases never exceed all's.",
            exact=False,
        ),
        _sum_check(
            "sexes_never_exceed_all",
            list(rt.SEX_GROUPS),
            "male + female never exceed all (cases of unknown sex are the rest).",
            exact=False,
        ),
        _population_partition_check(
            "race_group_populations_add_to_all",
            known,
            "The seven race groups' populations add up to all's.",
        ),
        _population_partition_check(
            "sex_populations_add_to_all",
            list(rt.SEX_GROUPS),
            "male + female populations = all's.",
        ),
        {
            "name": "counties_within_georgia",
            "description": (
                "County cases, plus one for each hidden county count of the "
                "all and sex rows (each is 1-4 or a group's case; a race group's "
                "NULL may be the race mask, so it counts 0), never exceed "
                "Georgia's, which also counts cases placed in no county "
                "(race_unknown aside)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, demographic, infection, "
                f"MAX(CASE WHEN county_fips IS NULL THEN {COUNT} END) AS state, "
                f"SUM(CASE WHEN county_fips IS NOT NULL THEN COALESCE({COUNT}, "
                "CASE WHEN demographic IN ('all', 'male', 'female') THEN 1 ELSE 0 "
                "END) END) AS counties FROM {object} WHERE demographic <> "
                "'race_unknown' GROUP BY year, demographic, infection) "
                "WHERE state IS NOT NULL AND counties > state"
            ),
            "mustBe": 0,
        },
        {
            "name": "county_populations_add_to_georgia",
            "description": (
                "County populations add up to Georgia's for every group but "
                "race_unknown."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, demographic, infection, "
                f"MAX(CASE WHEN county_fips IS NULL THEN {POPULATION} END) "
                "AS state, "
                f"SUM(CASE WHEN county_fips IS NOT NULL THEN {POPULATION} END) "
                "AS counties FROM {object} WHERE demographic <> 'race_unknown' "
                "GROUP BY year, demographic, infection) "
                "WHERE state IS NULL OR counties IS NULL OR state <> counties"
            ),
            "mustBe": 0,
        },
        {
            "name": "full_grid_every_year",
            "description": (
                f"Every year has {NUM_PLACES} places x {len(rt.DEMOGRAPHICS)} "
                f"groups x {len(INFECTIONS)} infections, less the dropped rows "
                "(the retired stages, the unrecorded race groups): "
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


def emit_contract(
    codes: dict[str, dict[str, int]],
    f: dict,
    manifest,
    kept: list[tuple[int, str | None]],
) -> None:
    """Emit the ODCS contract for the gold this run just wrote (``kept``:
    the place-years the race mask leaves unmasked)."""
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
            f"{rt.SOURCE}, Sexually Transmitted Diseases (STD), from case "
            f"reports to DPH; {rt.POPULATION_SOURCE}"
        ),
        source_url=_std.SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations,
        usage=USAGE,
        quality_checks=quality_checks(kept),
        # OASIS hides counts (1-4 in counties, groups under 100 residents)
        # and rates: NULL means hidden, masked or not computable; a 0 count
        # is a real zero (OASIS's null cell; county zeros are shown).
        suppressed_to_null=True,
        zero_is_real=True,
        pooled_min_count=rt.pooled_min_count("cases"),
        non_additive=[
            {
                "column": INFECTION,
                "reason": (
                    f"{POPULATION} is the place and group's whole population, "
                    "repeated on every infection row as the denominator of that "
                    "row's rate, so a sum across infections counts the same "
                    "residents again."
                ),
                "metrics": [POPULATION],
            }
        ],
        pooled_rates=[{"column": CRUDE, "numerator": COUNT, "denominator": POPULATION}],
        search_aliases={
            "en": [
                "STDs",
                "sexually transmitted diseases",
                "chlamydia",
                "gonorrhea",
                "syphilis",
                "venereal disease",
                "sexual health",
                "infectious disease",
                "STI cases",
                "STD by race",
            ],
            "es": [
                "ETS",
                "enfermedades de transmisión sexual",
                "clamidia",
                "gonorrea",
                "sífilis",
                "ITS",
                "enfermedad venérea",
                "salud sexual",
                "enfermedades infecciosas",
                "ITS por raza",
            ],
        },
    )


# =============================================================================
# 7. Pipeline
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
        # Decisions 6 and 7: rows that cannot exist, dropped per year.
        return _std.apply_drops(frame, year, DROPS, COUNT, manifest, dropped)

    combined, codes = _std.build_gold(
        years, LAYOUT, INFECTIONS, manifest, on_year=capture, drop=drop
    )
    manifest.add_note("rows_dropped", dropped)
    # Checked on the rows as OASIS publishes them, before the race mask: the
    # no-population mask's totals (decision 5), the drops' preconditions and
    # the pins (some quote figures the race mask NULLs).
    no_population = check_no_population_mask(combined, manifest)
    race_unknown = race_unknown_facts(combined)
    check_retired(combined)
    _std.check_no_other_statewide_zero(combined, LAYOUT)
    _std.assert_pins(combined, PINS, LAYOUT)
    combined, mask, kept = mask_unknown_race(combined, capture, manifest)
    del capture
    # The small groups' 2021-2023 fall the prose quotes is served (Georgia's
    # race series is unmasked from 2021).
    _std.assert_pins(combined, SMALL_GROUP_PINS, LAYOUT)
    check_count_nulls(combined, manifest, codes, race_unknown["null_rows"])
    f = facts(combined, manifest, no_population, race_unknown, mask, dropped)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year", "demographic", INFECTION])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    _std.export_by_year(combined, GOLD_DIR, LAYOUT, years)
    manifest.write(GOLD_DIR)

    emit_contract(codes, f, manifest, kept)

    # Free the gold frame before the validator's DuckDB pass (shared machine).
    rows = combined.height
    del combined
    gc.collect()
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {rows:,} rows")


if __name__ == "__main__":
    main()

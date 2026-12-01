"""Transform DOL OFLC H-2B wage offers into a Georgia gold series.

Source: the same U.S. Department of Labor OFLC **H-2B temporary
non-agricultural labor certification** disclosure data as
``h2b_certifications`` (one row per application: Form ETA-9142B). The bronze is
that topic's: this topic's bronze directory holds documentation only, and its
checksum table names the files read by relative path
(``../h2b_certifications/...``), so its own freshness gate pins them.

Bronze inputs (``bronze-data-structure.md``)
--------------------------------------------
- **Read**, through ``h2b_certifications.prepare_applications(...,
  extra_columns=WAGE_COLUMNS + CASE_NUMBER)``: the seven main disclosure
  workbooks, and - for the shared county placement - the topic's Census
  Geocoder answers and 2020 TIGER county boundaries. Every read guard, pin and
  county rule of ``h2b_certifications`` therefore runs here unchanged (the same
  Georgia applications, the same counties).
- The wage fields: ``BASIC_WAGE_RATE_FROM`` (the offered wage, or the bottom
  of an offered range; ``BASIC_WAGE_RATE_TO`` is filled on 57% of the averaged
  applications but tops a true range - above FROM - on 27% of them, 34% of
  their positions, and is not used) and ``PER`` (its unit: Hour, Week,
  Bi-Weekly, Month, Year, Piece Rate).

Measure family (data-cleaning-standards §2a): ONE - the wage offered on the
H-2B positions DOL certified. It is NOT in ``h2b_certifications``: a wage is a
price, not a count of job slots; the key-metric choice between it and
positions certified would be arbitrary, the one-sentence summary needs "and",
it covers only certified positions paid by the hour and does not sum across a
breakdown, and a second headline metric in the count table could never be
charted, defaulted or ranked by any serving surface. Here
``avg_hourly_wage_offer`` (unit currency) is the key metric;
``num_positions_with_wage`` is its N (``metric_component: denominator``, §4c,
as ``certified_personnel_compensation`` flags its N) and
``num_applications_with_wage`` the applications behind it (same-event
variant).

Gold shape (the siblings' shape, ``_wage_shared.build_wage_gold``)
-------------------------------------------------------------------
- ``year`` = the federal fiscal year of DOL's determination (from the
  sibling). FY2026 is the Q3 file: PARTIAL.
- **state rows** (``county_fips`` NULL): ``year`` x ``soc_occupation`` (the
  sibling's five named occupations + ``other`` + ``all``) - 7 rows a year.
- **county rows**: the complete 159-county x year grid, ``soc_occupation`` =
  ``all``. Counts are zero-filled; the wage is NULL exactly where no certified
  hourly position exists. Exempt from the domain's disclosure rule (rows are
  job orders; DOL publishes each wage with the employer's name).

Key decisions (each recorded on the manifest)
---------------------------------------------
- **Which positions**: every Georgia application with at least one certified
  position (``TOTAL_WORKERS_CERTIFIED`` > 0: certified and partially certified
  applications, including DOL's "(Returned)" certifications, which
  ``h2b_certifications`` also counts) - so the N reconciles to that topic's
  total (asserted per year: N + excluded = its pinned Georgia positions
  certified; DOL publishes no Georgia H-2B figure).
- **Position-weighted**: each application's wage counts once per certified
  position (``_wage_shared.expand_positions``), so the average is the wage of
  the average certified job slot, not of the average employer.
- **Hourly only**: ``PER = 'Hour'``. Every other unit is excluded and pinned
  (``EXPECTED_EXCLUDED``): 9 certified Georgia applications FY2020-FY2026 Q3
  (209 positions) - four FY2020 applications with a genuine weekly wage
  ($342-$393 a week at the bottom of the range), and five whose "weekly",
  "bi-weekly" or "yearly" wage is an hourly figure ($8.50-$18.33) - an evident
  unit slip, excluded rather than reinterpreted (§4b: never guess).
- **§4b**: an hourly offer below the federal minimum wage ($7.25) is
  impossible for a certified H-2B job (the offer must be at least the
  prevailing wage) and would be excluded and pinned; none exists
  (FY2020-FY2026 Q3 certified hourly offers run $8.59-$37.99).
- **Rounding**: averages to the cent.

Quality checks (§15b; ``_wage_shared.wage_quality_checks``): complete grids and
no year gaps; counts never NULL; the wage NULL exactly where N = 0; every
published wage in [$7.25, $100]; the occupation parts' N and applications sum
to ``all``; the ``all`` average equals the position-weighted average of the
parts to the cent; county N reconciles to the state N up to the unplaced
positions; the Georgia row pinned per year (average, N, applications).

Usage:
    uv run python -m src.etl.immigration.dol_oflc.h2b_wage_offers.transform
"""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

import polars as pl

from src.etl.immigration._grid import ALL
from src.etl.immigration.dol_oflc import _wage_shared as ws
from src.etl.immigration.dol_oflc.h2b_certifications import transform as sibling
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    IMMIGRATION_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    IMMIGRATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "h2b_wage_offers"
# Documentation only: the checksum table names ../h2b_certifications/ files.
BRONZE_DIR = Path("data/bronze/immigration/dol_oflc/h2b_wage_offers")
GOLD_DIR = Path("data/gold/immigration/h2b_wage_offers")
SOURCE_URL = sibling.SOURCE_URL

WAGE_RAW_COL, WAGE_TO_COL, UNIT_COL = sibling.WAGE_COLUMNS  # FROM, TO, PER
CASE_COL = "CASE_NUMBER"
HOURLY = "Hour"
FEDERAL_MINIMUM_WAGE = 7.25
# The plausibility ceiling every published cell's wage must stay under (the
# largest certified Georgia offer so far is $37.99 an hour).
WAGE_CEILING = 100.0
# A weekly/bi-weekly/monthly/yearly wage at or below this is an hourly rate
# typed under another unit.
HOURLY_LIKE_MAX = 100.0

CATEGORICAL = "soc_occupation"
CATEGORICAL_VALUES: list[str] = sibling.SOC_OCCUPATION_VALUES
YEARS: list[int] = sorted(sibling.EXPECTED_FILE_PROFILE)

KEY = "avg_hourly_wage_offer"
N_COL = "num_positions_with_wage"
APPS_COL = "num_applications_with_wage"

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    CATEGORICAL,
    KEY,
    N_COL,
    APPS_COL,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    CATEGORICAL: pl.Utf8,
    KEY: pl.Float64,
    N_COL: pl.Int64,
    APPS_COL: pl.Int64,
    "detail_level": pl.Utf8,
}
METRIC_COLUMNS = [KEY, N_COL, APPS_COL]
COUNT_COLUMNS = [N_COL, APPS_COL]
NATURAL_KEYS = ["year", "county_fips", CATEGORICAL]
STATE_KEYS = ["year", CATEGORICAL]

# Certified applications excluded per fiscal year, measured on the bronze:
# year -> (applications paid per another unit, their certified positions,
# applications masked by §4b, their positions). A drift stops the run.
EXPECTED_EXCLUDED: dict[int, tuple[int, int, int, int]] = {
    2020: (5, 115, 0, 0),
    2023: (1, 60, 0, 0),
    2024: (1, 15, 0, 0),
    2025: (2, 19, 0, 0),
}

# The Georgia row (state, soc_occupation 'all') per fiscal year: (average
# hourly offer, positions, applications). Measured on the bronze; a drift
# stops the run and fails the contract check.
EXPECTED_STATE: dict[int, tuple[float, int, int]] = {
    2020: (13.05, 3_843, 135),
    2021: (13.29, 3_745, 143),
    2022: (13.85, 5_870, 232),
    2023: (14.85, 5_684, 216),
    2024: (15.59, 6_256, 247),
    2025: (16.76, 6_270, 241),
    2026: (17.82, 5_993, 237),
}

# =============================================================================
# 2. Wage rows
# =============================================================================


def prepare_wage_applications(
    manifest: TransformManifest, facts: dict
) -> tuple[pl.DataFrame, dict]:
    """The sibling's Georgia applications, filtered to the averaged wage rows."""
    apps = sibling.prepare_applications(
        manifest,
        facts,
        extra_columns=[*sibling.WAGE_COLUMNS, CASE_COL, "_decision_date"],
    )
    kept, wage_facts = ws.select_wage_applications(
        apps,
        manifest,
        wage_raw_col=WAGE_RAW_COL,
        unit_col=UNIT_COL,
        unit=HOURLY,
        floor=FEDERAL_MINIMUM_WAGE,
        floor_reason="hourly wage offer below the $7.25 federal minimum wage "
        "(impossible for a certified H-2B job)",
        expected=EXPECTED_EXCLUDED,
        hourly_like_max=HOURLY_LIKE_MAX,
    )
    reconcile_to_sibling(wage_facts)
    wage_facts["placement_in_table"] = ws.placement_in_table(facts, kept, CASE_COL)
    wage_facts["offered_ranges"] = offered_ranges(kept)
    end = date.fromisoformat(facts["partial"]["window_end"])
    wage_facts["partial_window"] = ws.partial_window_bias(
        kept, ws.MEAN, facts["partial"]["year"], (end.month, end.day)
    )
    ws.demote_unpublished_categoricals(manifest, [CATEGORICAL])
    return kept, wage_facts


def offered_ranges(kept: pl.DataFrame) -> dict:
    """How often the offer is a range (FROM-TO), and how wide, by position.

    The average uses the bottom (FROM); where a range is offered, the top is
    what a worker may reach, so the share of positions on a range - and how
    far the tops sit above the bottoms - says how much the average understates
    the offer (widest in forestry: $11.51-$25.06 on average).
    """
    to = (
        pl.col(WAGE_TO_COL)
        .cast(pl.Utf8)
        .str.strip_chars()
        .str.replace_all(r"[$,]", "")
        .cast(pl.Float64, strict=False)
    )
    ranged = kept.with_columns(to.alias("_to")).filter(
        pl.col("_to").is_not_null() & (pl.col("_to") > pl.col("_wage"))
    )
    total = int(kept["_certified"].sum())
    by_occ = (
        ranged.group_by(CATEGORICAL)
        .agg(
            pl.col("_certified").sum().alias("positions"),
            (
                (pl.col("_wage") * pl.col("_certified")).sum()
                / pl.col("_certified").sum()
            ).alias("avg_from"),
            (
                (pl.col("_to") * pl.col("_certified")).sum()
                / pl.col("_certified").sum()
            ).alias("avg_to"),
        )
        .sort("positions", descending=True)
    )
    return {
        "positions_with_a_range": int(ranged["_certified"].sum()),
        "positions_averaged": total,
        "share_of_positions": round(int(ranged["_certified"].sum()) / total, 4),
        "by_occupation": [
            {
                "soc_occupation": o,
                "positions": int(n),
                "avg_bottom": round(f, 2),
                "avg_top": round(tp, 2),
            }
            for o, n, f, tp in by_occ.iter_rows()
        ],
    }


def reconcile_to_sibling(wage_facts: dict) -> None:
    """Every certified position is either averaged or excluded (and pinned)."""
    for year, tally in wage_facts["by_year"].items():
        pinned = sibling.EXPECTED_FILE_PROFILE[int(year)][3]
        if tally["certified_positions"] != pinned:
            raise ValueError(
                f"FY{year}: certified positions {tally['certified_positions']:,} "
                f"!= h2b_certifications' pinned Georgia total {pinned:,}"
            )


def unplaced_by_year(kept: pl.DataFrame) -> dict[int, tuple[int, int]]:
    """Per year: (positions, applications) with no county - state grain only."""
    rows = (
        kept.filter(pl.col("county_fips").is_null())
        .group_by("year")
        .agg(pl.col("_certified").sum(), pl.len())
    )
    return {int(y): (int(p), int(a)) for y, p, a in rows.iter_rows()}


def build_gold(kept: pl.DataFrame) -> pl.DataFrame:
    positions = ws.expand_positions(
        kept.select(
            "year", "county_fips", CATEGORICAL, "_wage", "_certified", CASE_COL
        ),
        "_wage",
        "_certified",
        CASE_COL,
    )
    aggs = ws.wage_aggs(ws.MEAN, "_wage", CASE_COL, KEY, N_COL, APPS_COL)
    gold = ws.build_wage_gold(
        positions, YEARS, CATEGORICAL, CATEGORICAL_VALUES, aggs, COUNT_COLUMNS
    )
    return pl.concat(harmonize_columns([gold], STANDARD_COLUMNS, TARGET_TYPES))


def assert_state_pins(gold: pl.DataFrame, wage_facts: dict) -> dict:
    """The Georgia row per year equals the pins; N + excluded = certified."""
    observed = ws.state_summary(gold, CATEGORICAL, [KEY, N_COL, APPS_COL])
    if observed != EXPECTED_STATE:
        raise ValueError(f"Georgia rows {observed} != pinned {EXPECTED_STATE}")
    for year, (_, n, _) in observed.items():
        tally = wage_facts["by_year"][str(year)]
        excluded = tally["other_unit_positions"] + tally["masked_positions"]
        if n + excluded != tally["certified_positions"]:
            raise ValueError(
                f"FY{year}: {n:,} averaged + {excluded:,} excluded positions != "
                f"{tally['certified_positions']:,} certified"
            )
    return observed


# =============================================================================
# 3. Contract prose, columns and quality checks
# =============================================================================


def _fmt_date(iso: str) -> str:
    return sibling._fmt_date(iso)


def _range_prose(wage_facts: dict) -> str:
    """Offered ranges: how much the bottom-of-range average can understate."""
    r = wage_facts["offered_ranges"]
    top = r["by_occupation"][:2]
    detail = "; ".join(
        f"{o['soc_occupation']} ${o['avg_bottom']:,.2f}-${o['avg_top']:,.2f}"
        for o in top
    )
    return (
        f"{r['share_of_positions']:.0%} of the averaged positions (FY2020-FY2026) "
        "were offered a range rather than one rate; the average uses the bottom, "
        "so it understates what those workers could earn, most where the ranges "
        "are widest (position-weighted bottom and top of the ranged offers, "
        f"largest occupations: {detail})."
    )


def _unit_split_prose(wage_facts: dict) -> str:
    """How many excluded offers are genuine weekly wages, how many hourly slips."""
    split = wage_facts["other_unit_split"]
    genuine, slips = split["genuine_unit"], split["hourly_like"]
    return (
        f"{genuine['applications']} of them state a genuine weekly wage "
        f"(${genuine['min_wage']:,.2f}-${genuine['max_wage']:,.2f} a week); the "
        f"other {slips['applications']} ({slips['positions']:,} positions) state "
        f"an hourly figure (${slips['min_wage']:,.2f}-${slips['max_wage']:,.2f}) "
        "under another unit - an evident unit slip - and are excluded rather "
        "than reinterpreted."
    )


def build_limitations(facts: dict, wage_facts: dict, state: dict, gaps: dict) -> str:
    partial = facts["partial"]
    by_year = wage_facts["by_year"]
    excluded = "; ".join(
        f"FY{y} {t['other_unit_applications']} "
        + ("application" if t["other_unit_applications"] == 1 else "applications")
        + f" ({t['other_unit_positions']:,} positions)"
        for y, t in by_year.items()
        if t["other_unit_applications"]
    )
    averages = "; ".join(f"FY{y} ${w:,.2f}" for y, (w, _, _) in sorted(state.items()))
    returned = "; ".join(
        f"FY{y} {r['positions_certified']:,} positions"
        for y, r in facts["returned_certifications"].items()
    )
    unplaced = "; ".join(
        f"FY{y}: {p:,} positions on {a} "
        + ("application" if a == 1 else "applications")
        for y, (p, a) in sorted(gaps.items())
        if p
    )
    return " ".join(
        [
            "Federal fiscal years (October 1 - September 30), not calendar years: "
            "`year` is the fiscal year of DOL's final determination on the "
            f"application. FY{partial['year']} is PARTIAL: decisions through "
            f"{_fmt_date(partial['window_end'])} only (DOL's Q{partial['quarter']} "
            "file); do not compare it with complete years. "
            + ws.partial_window_prose(
                wage_facts["partial_window"],
                ws.MEAN,
                partial["year"],
                lambda v: f"${v:,.2f}",
            ),
            "What the wage is: the basic hourly wage the employer offered for the "
            "H-2B job (BASIC_WAGE_RATE_FROM - the bottom of the range where the "
            "application offers a range), which must be at least the prevailing "
            "wage DOL determined for the occupation and area. It is an offer, not "
            "earnings: overtime and hours actually worked are not in it. The "
            "average is weighted by positions certified - each application's "
            "offer counts once per certified position - and covers every Georgia "
            "application DOL certified at least one position on (the positions "
            "h2b_certifications counts), except those paid per another unit. "
            f"Georgia averages: {averages}.",
            _range_prose(wage_facts),
            "It includes the certifications DOL marks '(Returned)' - returned to "
            "DOL unused, most often because the H-2B visa cap was reached, with "
            "the job often filed again later - as h2b_certifications and DOL's "
            f"own totals do ({returned}); a re-filed job's offer can therefore "
            "count twice.",
            "Excluded: applications whose wage is stated per week, two weeks, "
            f"month or year - {excluded}. {_unit_split_prose(wage_facts)} "
            "Positions averaged plus "
            "positions excluded equal h2b_certifications' Georgia positions "
            "certified in every year. An hourly offer below the $7.25 federal "
            "minimum wage would be excluded as impossible; none exists.",
            "Geography is the application's FIRST worksite, placed exactly as "
            "in h2b_certifications (DOL's county, corrected from the geocoded "
            "street address where certain, then by the certain-only ZIP rule; "
            "blank counties from the address or the ZIP's population-dominant "
            "county) - see that topic's limitations for the counts and risks. "
            + (
                f"Applications with no placeable county count in the state rows "
                f"only ({unplaced}), so county positions sum to fewer than the "
                "state's in those years."
                if unplaced
                else "Every application has a county."
            ),
            "`soc_occupation` uses h2b_certifications' five named occupations "
            "(the five with the most Georgia positions certified) and 'other'; "
            "county rows are totals ('all'). A county or occupation average may "
            "rest on a single employer's application - read it with "
            "num_applications_with_wage. No suppression: rows are applications, "
            "not people, and DOL publishes each offer with the employer's name. "
            "An average is NULL only where no certified hourly position exists.",
        ]
    )


def build_columns(facts: dict, wage_facts: dict) -> list[dict]:
    """Contract column declaration - MUST follow STANDARD_COLUMNS minus detail_level."""
    partial = facts["partial"]
    soc_list = "; ".join(
        f"'{name}' = SOC {code} {sibling.SOC_TITLES[code]}"
        for code, name in sibling.SOC_OCCUPATION_CODES.items()
    )
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2025,
            "description": (
                "Federal fiscal year (October 1 - September 30) of DOL's final "
                "determination on the application, NOT the calendar year. "
                f"FY{min(YEARS)}-FY{partial['year']}; FY{partial['year']} is "
                f"partial (decisions through {_fmt_date(partial['window_end'])})."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit FIPS of the county of the application's first worksite. "
                "NULL on statewide rows. "
                + ws.county_placement_prose(
                    "h2b_certifications", facts, wage_facts["placement_in_table"]
                )
            ),
        },
        {
            "name": CATEGORICAL,
            "type": "string",
            "nullable": False,
            "validValues": CATEGORICAL_VALUES,
            "example": ALL,
            "label": "Occupation",
            "short_description": "Occupation (SOC) of the job: top five, other, all.",
            "description": (
                "Occupation of the job (Standard Occupational Classification): "
                f"{soc_list}; 'other' = every other occupation; 'all' = every "
                "occupation. The same five named occupations as "
                "h2b_certifications. Statewide rows only; county rows are 'all'."
            ),
        },
        {
            "name": KEY,
            "type": "float64",
            "unit": "currency",
            "key_metric": True,
            "example": 16.76,
            "label": "Average Hourly Wage Offer (H-2B)",
            "short_description": (
                "Average hourly wage offered on certified H-2B positions, in dollars."
            ),
            "description": (
                "Average basic hourly wage (US dollars) offered on the H-2B "
                "positions DOL certified in the fiscal year (BASIC_WAGE_RATE_FROM "
                "where PER = 'Hour'; the bottom of an offered range), weighted by "
                "positions certified and rounded to the cent. At least the "
                "prevailing wage by rule; an offer, not earnings (no overtime). "
                "Never sum or average across rows: a county or occupation average "
                "is not additive."
            ),
            "null_meaning": (
                "No certified H-2B position in the cell was offered an hourly "
                "wage (num_positions_with_wage is 0)."
            ),
        },
        {
            "name": N_COL,
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "example": 6270,
            "label": "Positions in the Average",
            "short_description": (
                "Certified H-2B positions paid by the hour - the average's N."
            ),
            "description": (
                "Number of H-2B positions certified in the fiscal year on "
                "applications paid by the hour - the N the average is taken "
                "over. Equals h2b_certifications' num_positions_certified minus "
                "the positions on applications paid per another unit."
            ),
        },
        {
            "name": APPS_COL,
            "type": "int64",
            "unit": "count",
            "example": 241,
            "label": "Applications in the Average",
            "short_description": (
                "Certified H-2B applications paid by the hour behind the average."
            ),
            "description": (
                "Number of distinct H-2B applications behind the average: those "
                "with at least one certified position and an hourly wage offer. "
                "A small number means the average reflects few employers."
            ),
        },
    ]


def build_quality_checks(state: dict, gaps: dict) -> list[dict]:
    return ws.wage_quality_checks(
        categorical=CATEGORICAL,
        n_parts=len(CATEGORICAL_VALUES) - 1,
        wage_col=KEY,
        n_col=N_COL,
        apps_col=APPS_COL,
        stat=ws.MEAN,
        state_pins=state,
        unplaced=gaps,
        wage_bounds=(FEDERAL_MINIMUM_WAGE, WAGE_CEILING),
        wage_label="an hourly wage offer in dollars",
    )


def emit_contract(facts: dict, wage_facts: dict, state: dict, gaps: dict) -> None:
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="H-2B Wage Offers",
        summary=(
            "Average hourly wage offered on the H-2B non-farm positions the "
            "Labor Department certified for Georgia worksites each fiscal year, "
            "by county and occupation."
        ),
        description=(
            "The average hourly wage employers offered on the H-2B temporary "
            "non-agricultural positions DOL's Office of Foreign Labor Certification "
            "certified for Georgia worksites, by federal fiscal year, weighted by "
            "positions certified: statewide by occupation (SOC) and by the county "
            "of the application's first worksite, with the positions and "
            "applications behind each average. The same applications as "
            "h2b_certifications, which counts the positions. From OFLC's H-2B "
            "program disclosure data, FY2020 through the third quarter of FY2026."
        ),
        usage=(
            "Star-schema fact table. State rows (county_fips NULL) carry one row "
            "per soc_occupation plus 'all'; county rows are totals ('all') on a "
            "complete 159-county grid. avg_hourly_wage_offer is a weighted "
            "average: never sum or average it across rows - combine cells by "
            "weighting with num_positions_with_wage. `year` is the federal fiscal "
            "year; the last year is partial. Read directly with DuckDB over "
            "Parquet."
        ),
        columns=build_columns(facts, wage_facts),
        source=(
            "U.S. Department of Labor, Employment and Training Administration, "
            "Office of Foreign Labor Certification: H-2B program disclosure data "
            "(Performance Data), FY2020-FY2026 Q3"
        ),
        source_url=SOURCE_URL,
        update_frequency="quarterly",
        year_range=(min(YEARS), max(YEARS)),
        limitations=build_limitations(facts, wage_facts, state, gaps),
        quality_checks=build_quality_checks(state, gaps),
        # No suppression (exempt: rows are job orders). Counts are complete and
        # zeros real; the average is NULL only where its N is 0.
        suppressed_to_null=False,
        zero_is_real=True,
        default_detail="states",
        search_aliases={
            "en": [
                "seasonal worker pay",
                "landscaping wages",
                "housekeeping wages",
                "hourly pay offers",
                "guest worker wages",
                "temporary worker wages",
                "seasonal work visa pay",
                "migrant worker pay",
                "immigrant worker wages",
                "labor immigration",
            ],
            "es": [
                "salarios de temporada",
                "sueldos de jardinería",
                "salarios de limpieza",
                "pago por hora",
                "salarios de trabajadores temporales",
                "pago de visas temporales",
                "salarios de migrantes",
                "sueldos de trabajadores inmigrantes",
                "inmigración laboral",
            ],
        },
    )


# =============================================================================
# 4. main()
# =============================================================================


def record_notes(
    manifest: TransformManifest, facts: dict, wage_facts: dict, gaps: dict
) -> None:
    manifest.add_note("wage_selection", wage_facts)
    manifest.add_note(
        "unplaced_state_only",
        {str(y): {"positions": p, "applications": a} for y, (p, a) in gaps.items()},
    )
    manifest.add_note(
        "sibling",
        "Georgia applications read through h2b_certifications."
        "prepare_applications (same bronze, pins, counties); its facts follow "
        "under their own keys.",
    )
    for key in sorted(facts):
        manifest.add_note(f"sibling_{key}", facts[key])


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    facts = sibling.new_facts()

    # 1. The sibling's Georgia applications, filtered to the averaged wages.
    kept, wage_facts = prepare_wage_applications(manifest, facts)
    gaps = unplaced_by_year(kept)

    # 2. Both grains (complete grids) over positions.
    combined = build_gold(kept)

    # 3. Geography nulling, collision guard, dedup (a formality on complete
    #    grids: no key can repeat).
    combined = null_aggregate_geography(
        combined,
        "detail_level",
        IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    assert_no_natural_key_collisions(combined, NATURAL_KEYS, METRIC_COLUMNS)
    combined = deduplicate_by_levels(
        combined,
        {"county": NATURAL_KEYS, "state": STATE_KEYS},
        sort_col=N_COL,
    )

    # 4. Hard pins, then pre-export sanity.
    state = assert_state_pins(combined, wage_facts)
    spikes = check_null_rate_spikes(combined, COUNT_COLUMNS)
    if spikes.status != "pass":
        raise ValueError(f"unexpected NULL-rate spikes: {spikes.details}")
    validate_output(
        combined,
        required_non_null=["year", CATEGORICAL, *COUNT_COLUMNS, "detail_level"],
    )

    # 5. Manifest, export.
    record_notes(manifest, facts, wage_facts, gaps)
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    # 6. Contract, then ALWAYS LAST: validate the gold against it.
    emit_contract(facts, wage_facts, state, gaps)
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height:,} rows; {state}")


if __name__ == "__main__":
    main()

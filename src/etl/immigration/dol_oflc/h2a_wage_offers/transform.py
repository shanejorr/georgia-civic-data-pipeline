"""Transform DOL OFLC H-2A wage offers into a Georgia gold series.

Source: the same U.S. Department of Labor OFLC **H-2A temporary agricultural
labor certification** disclosure data as ``h2a_certifications`` (one row per
application: Form ETA-9142A with its ETA-790A job order). The bronze is that
topic's: this topic's bronze directory holds documentation only, and its
checksum table names the files read by relative path
(``../h2a_certifications/...``), so its own freshness gate pins them.

Bronze inputs (``bronze-data-structure.md``)
--------------------------------------------
- **Read**, through ``h2a_certifications.prepare_applications(...,
  extra_columns=WAGE_COLUMNS + CASE_NUMBER)``: the seven main disclosure
  workbooks, and - for the shared county placement - the topic's Census
  Geocoder answers and 2020 TIGER county boundaries. Every read guard, pin and
  county rule of ``h2a_certifications`` therefore runs here unchanged (the same
  Georgia applications, the same counties).
- The wage fields: ``WAGE_OFFER`` ("Wage paid to workers subject to the
  temporary labor certification", Form ETA-790A item A.8b) and ``PER`` (its
  unit, "Hour" or "Month", item A.8c).

Measure family (data-cleaning-standards §2a): ONE - the wage offered on the
H-2A positions DOL certified. It is NOT in ``h2a_certifications``: a wage is a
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
  position (``TOTAL_WORKERS_H2A_CERTIFIED`` > 0) - the positions
  ``h2a_certifications`` counts as certified, so the N reconciles to that
  topic's total (asserted per year: N + excluded = DOL's published Georgia
  positions certified). That includes the one FY2022 withdrawn application
  DOL credits with 1 certified position.
- **Position-weighted**: each application's wage counts once per certified
  position (``_wage_shared.expand_positions``), so the average is the wage of
  the average certified job slot, not of the average employer.
- **Hourly only**: ``PER = 'Hour'``. ``PER = 'Month'`` is excluded and pinned
  (``EXPECTED_EXCLUDED``): one genuine monthly range-livestock job order a year
  (about $1,700-$2,060 a month) and, from FY2024, a few job orders whose
  "monthly" wage is an hourly rate at or near the AEWR ($14.68, $16.08,
  $12.27; one FY2026 order states $16.00) - an evident unit slip, excluded
  rather than reinterpreted (§4b: never guess).
- **§4b**: an hourly offer below the federal minimum wage ($7.25) is
  impossible for a certified H-2A job (the offer must be at least the AEWR,
  itself far above it) and would be excluded and pinned; none exists
  (FY2020-FY2026 Q3 certified hourly offers run $10.52-$34.69). Piece rates
  (``PIECE_RATE_OFFER``) are not part of the hourly offer and are not read.
- **Rounding**: averages to the cent.

Quality checks (§15b; ``_wage_shared.wage_quality_checks``): complete grids and
no year gaps; counts never NULL; the wage NULL exactly where N = 0; every
published wage in [$7.25, $100]; the occupation parts' N and applications sum
to ``all``; the ``all`` average equals the position-weighted average of the
parts to the cent; county N reconciles to the state N up to the unplaced
positions; the Georgia row pinned per year (average, N, applications).

Usage:
    uv run python -m src.etl.immigration.dol_oflc.h2a_wage_offers.transform
"""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

import polars as pl

from src.etl.immigration._grid import ALL
from src.etl.immigration.dol_oflc import _wage_shared as ws
from src.etl.immigration.dol_oflc.h2a_certifications import transform as sibling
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

TOPIC = "h2a_wage_offers"
# Documentation only: the checksum table names ../h2a_certifications/ files.
BRONZE_DIR = Path("data/bronze/immigration/dol_oflc/h2a_wage_offers")
GOLD_DIR = Path("data/gold/immigration/h2a_wage_offers")
SOURCE_URL = sibling.SOURCE_URL
# CRS In Focus IF12408: DOL's October 2, 2025 interim final rule (new AEWRs).
AEWR_RULE_URL = "https://www.congress.gov/crs-product/IF12408"

WAGE_RAW_COL, UNIT_COL = sibling.WAGE_COLUMNS  # WAGE_OFFER, PER
CASE_COL = "CASE_NUMBER"
HOURLY = "Hour"
FEDERAL_MINIMUM_WAGE = 7.25
# The plausibility ceiling every published cell's wage must stay under (the
# largest certified Georgia offer so far is $34.69 an hour).
WAGE_CEILING = 100.0
# A "monthly" wage at or below this is an hourly rate typed under 'Month'.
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
    2020: (1, 6, 0, 0),
    2021: (1, 6, 0, 0),
    2022: (1, 6, 0, 0),
    2023: (1, 4, 0, 0),
    2024: (6, 863, 0, 0),
    2025: (3, 42, 0, 0),
    2026: (7, 568, 0, 0),
}

# The Georgia row (state, soc_occupation 'all') per fiscal year: (average
# hourly offer, positions, applications). Measured on the bronze; a drift
# stops the run and fails the contract check.
EXPECTED_STATE: dict[int, tuple[float, int, int]] = {
    2020: (11.66, 27_608, 376),
    2021: (11.76, 35_199, 503),
    2022: (12.0, 34_968, 579),
    2023: (13.52, 37_532, 688),
    2024: (14.63, 42_573, 814),
    2025: (16.01, 42_681, 839),
    2026: (12.75, 39_018, 725),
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
        extra_columns=[WAGE_RAW_COL, UNIT_COL, CASE_COL, "_decision_date"],
    )
    kept, wage_facts = ws.select_wage_applications(
        apps,
        manifest,
        wage_raw_col=WAGE_RAW_COL,
        unit_col=UNIT_COL,
        unit=HOURLY,
        floor=FEDERAL_MINIMUM_WAGE,
        floor_reason="hourly wage offer below the $7.25 federal minimum wage "
        "(impossible for a certified H-2A job)",
        expected=EXPECTED_EXCLUDED,
        hourly_like_max=HOURLY_LIKE_MAX,
    )
    reconcile_to_sibling(wage_facts)
    wage_facts["placement_in_table"] = ws.placement_in_table(facts, kept, CASE_COL)
    end = date.fromisoformat(facts["partial"]["window_end"])
    wage_facts["partial_window"] = ws.partial_window_bias(
        kept, ws.MEAN, facts["partial"]["year"], (end.month, end.day)
    )
    ws.demote_unpublished_categoricals(manifest, [CATEGORICAL])
    return kept, wage_facts


def reconcile_to_sibling(wage_facts: dict) -> None:
    """Every certified position is either averaged or excluded (and pinned)."""
    for year, tally in wage_facts["by_year"].items():
        published = sibling.DOL_SELECTED_STATISTICS_GA_CERTIFIED[int(year)]
        if tally["certified_positions"] != published:
            raise ValueError(
                f"FY{year}: certified positions {tally['certified_positions']:,} "
                f"!= DOL's published Georgia figure {published:,}"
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


def _unit_split_prose(wage_facts: dict) -> str:
    """How many excluded monthly offers are genuine, and how many hourly slips."""
    split = wage_facts["other_unit_split"]
    genuine, slips = split["genuine_unit"], split["hourly_like"]
    return (
        f"{genuine['applications']} of them are livestock jobs (SOC 45-2093) "
        f"paid a genuine monthly wage (${genuine['min_wage']:,.2f}-"
        f"${genuine['max_wage']:,.2f} a month); the other "
        f"{slips['applications']} ({slips['positions']:,} positions, all from "
        "FY2024 on) state an hourly rate "
        f"(${slips['min_wage']:,.2f}-${slips['max_wage']:,.2f}, at or near the "
        "AEWR) under "
        "'Month' - an evident unit slip - and are excluded rather than "
        "reinterpreted."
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
            "What the wage is: the hourly wage the employer offered on the H-2A "
            "job order (WAGE_OFFER, Form ETA-790A item A.8b), which must be at "
            "least the Adverse Effect Wage Rate (AEWR) DOL sets for the "
            "occupation and state - so the Georgia average largely tracks "
            "Georgia's AEWR. It is an offer, not earnings: piece-rate pay, "
            "overtime and hours actually worked are not in it. The average is "
            "weighted by positions certified - each application's offer counts "
            "once per certified position - and covers every Georgia application "
            "DOL certified at least one position on (the positions "
            "h2a_certifications counts), except those paid per another unit. "
            f"Georgia averages: {averages}.",
            "FY2026 is not comparable with earlier years for a second reason: "
            "DOL's October 2, 2025 interim final rule replaced the AEWR "
            "methodology (occupation- and skill-level rates from BLS OEWS "
            "wages, replacing the USDA Farm Labor Survey) for job orders filed "
            f"from that date (Congressional Research Service, {AEWR_RULE_URL}); "
            "Georgia's FY2026 offers include lower rates than FY2025's.",
            "Excluded: job orders whose wage is stated per month - "
            f"{excluded}. {_unit_split_prose(wage_facts)} "
            "Positions averaged plus positions excluded equal DOL's published "
            "Georgia positions certified in every year. An hourly offer below "
            "the $7.25 federal minimum wage would be excluded as impossible; "
            "none exists.",
            "Geography is the application's FIRST worksite, placed exactly as "
            "in h2a_certifications (DOL's county, corrected from the geocoded "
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
            "`soc_occupation` uses h2a_certifications' five named occupations "
            "(the five with the most Georgia positions certified) and 'other'; "
            "county rows are totals ('all'). A county or occupation average may "
            "rest on a single employer's job order - read it with "
            "num_applications_with_wage. No suppression: rows are job orders, "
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
            "example": "13071",
            "description": (
                "5-digit FIPS of the county of the application's first worksite. "
                "NULL on statewide rows. "
                + ws.county_placement_prose(
                    "h2a_certifications", facts, wage_facts["placement_in_table"]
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
                "Occupation of the job order (Standard Occupational "
                f"Classification): {soc_list}; 'other' = every other occupation; "
                "'all' = every occupation. The same five named occupations as "
                "h2a_certifications. Statewide rows only; county rows are 'all'."
            ),
        },
        {
            "name": KEY,
            "type": "float64",
            "unit": "currency",
            "key_metric": True,
            "example": 16.01,
            "label": "Average Hourly Wage Offer (H-2A)",
            "short_description": (
                "Average hourly wage offered on certified H-2A positions, in dollars."
            ),
            "description": (
                "Average hourly wage (US dollars) offered on the job orders of "
                "the H-2A positions DOL certified in the fiscal year (WAGE_OFFER "
                "where PER = 'Hour'), weighted by positions certified and rounded "
                "to the cent. At least the Adverse Effect Wage Rate by rule, so it "
                "largely tracks Georgia's AEWR; an offer, not earnings (no piece "
                "rates or overtime). Never sum or average across rows: a county or "
                "occupation average is not additive."
            ),
            "null_meaning": (
                "No certified H-2A position in the cell was offered an hourly "
                "wage (num_positions_with_wage is 0)."
            ),
        },
        {
            "name": N_COL,
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "example": 42681,
            "label": "Positions in the Average",
            "short_description": (
                "Certified H-2A positions paid by the hour - the average's N."
            ),
            "description": (
                "Number of H-2A positions certified in the fiscal year on job "
                "orders paid by the hour - the N the average is taken over. "
                "Equals h2a_certifications' num_positions_certified minus the "
                "positions on job orders paid per month."
            ),
        },
        {
            "name": APPS_COL,
            "type": "int64",
            "unit": "count",
            "example": 839,
            "label": "Applications in the Average",
            "short_description": (
                "Certified H-2A applications paid by the hour behind the average."
            ),
            "description": (
                "Number of distinct H-2A applications (job orders) behind the "
                "average: those with at least one certified position and an "
                "hourly wage offer. A small number means the average reflects "
                "few employers."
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
        title="H-2A Wage Offers",
        summary=(
            "Average hourly wage offered on the H-2A farmworker positions the "
            "Labor Department certified for Georgia worksites each fiscal year, "
            "by county and occupation."
        ),
        description=(
            "The average hourly wage employers offered on the H-2A temporary "
            "agricultural positions DOL's Office of Foreign Labor Certification "
            "certified for Georgia worksites, by federal fiscal year, weighted by "
            "positions certified: statewide by occupation (SOC) and by the county "
            "of the application's first worksite, with the positions and "
            "applications behind each average. The same applications as "
            "h2a_certifications, which counts the positions. From OFLC's H-2A "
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
            "Office of Foreign Labor Certification: H-2A program disclosure data "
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
                "farmworker pay",
                "farm wages",
                "agricultural wages",
                "hourly farm pay",
                "H-2A pay rates",
                "farmworker visa wages",
                "migrant farmworker pay",
                "immigrant farmworker wages",
                "labor immigration",
                "guest worker wages",
            ],
            "es": [
                "salarios de campesinos",
                "sueldos agrícolas",
                "pago por hora agrícola",
                "salarios de jornaleros",
                "pago H-2A",
                "salarios de campesinos migrantes",
                "sueldos de inmigrantes agrícolas",
                "inmigración laboral",
                "salarios de trabajadores temporales",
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
        "Georgia applications read through h2a_certifications."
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

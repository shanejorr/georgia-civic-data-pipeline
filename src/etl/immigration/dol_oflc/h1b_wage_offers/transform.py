"""Transform DOL OFLC H-1B / H-1B1 / E-3 wage offers into a Georgia gold series.

Source: the same U.S. Department of Labor OFLC **labor condition application
(LCA)** disclosure data as ``h1b_lca_positions`` (Form ETA-9035/9035E, one row
per application, quarterly workbooks per federal fiscal year). The bronze is
that topic's: this topic's bronze directory holds documentation only, and its
checksum table names the files read by relative path
(``../h1b_lca_positions/...``), so its own freshness gate pins them.

Bronze inputs (``bronze-data-structure.md``)
--------------------------------------------
- **Read**, through ``h1b_lca_positions.prepare_applications(...,
  extra_columns=WAGE_COLUMNS + CASE_NUMBER)``: the 25 disclosure workbooks
  (through that topic's DuckDB -> cached-parquet reader, whose projection now
  carries the wage columns), and - for the shared county placement - the
  topic's Census Geocoder answers and 2020 TIGER county boundaries. Every read
  guard, the union-and-deduplicate rule, DOL's counting rule, every pin and
  every county rule of ``h1b_lca_positions`` run here unchanged.
- The wage fields: ``WAGE_RATE_OF_PAY_FROM`` (the wage rate the employer will
  pay; the bottom of a range where ``WAGE_RATE_OF_PAY_TO`` is also given),
  ``WAGE_UNIT_OF_PAY`` (Year, Hour, Month, Week, Bi-Weekly), and the
  ``PREVAILING_WAGE`` / ``PW_UNIT_OF_PAY`` of the first worksite (used only
  for the §4b test).

Measure family (data-cleaning-standards §2a): ONE - the wage offered on the
LCA positions DOL certified. It is NOT in ``h1b_lca_positions``: a wage is a
price, not a count of job slots; the key-metric choice between it and
positions certified would be arbitrary, the one-sentence summary needs "and",
it covers only certified positions with an annual wage and a median does not
sum across a breakdown, and a second headline metric in the count table could
never be charted, defaulted or ranked by any serving surface. Here
``median_annual_wage_offer`` (unit currency) is the key metric;
``num_positions_with_wage`` is its N (``metric_component: denominator``, §4c)
and ``num_applications_with_wage`` the LCAs behind it (same-event variant).

Gold shape (the siblings' shape, ``_wage_shared.build_wage_gold``)
-------------------------------------------------------------------
- ``year`` = the federal fiscal year of DOL's determination (from the
  sibling). FY2026 is the cumulative Q3 file: PARTIAL.
- **state rows** (``county_fips`` NULL): ``year`` x ``occupation_group`` (the
  sibling's six groups + ``all``) - 7 rows a year.
- **county rows**: the complete 159-county x year grid, ``occupation_group`` =
  ``all``. Counts are zero-filled; the median is NULL exactly where no
  certified annual-wage position exists. Exempt from the domain's disclosure
  rule (rows are LCAs; DOL publishes each wage with the employer's name).

Key decisions (each recorded on the manifest)
---------------------------------------------
- **Which positions**: the positions ``h1b_lca_positions`` counts as certified
  under DOL's rule (``Certified`` LCAs, plus ``Certified - Withdrawn`` LCAs
  certified in the same fiscal year) - so the N reconciles to that topic's
  total (asserted per year: N + excluded = its pinned Georgia positions
  certified, DOL's published figure FY2020-FY2025).
- **Position-weighted median**: each LCA's wage counts once per certified
  position (``_wage_shared.expand_positions``), so the median is the offered
  wage of the median certified position (96-97% of Georgia LCAs are for one
  position). An even count takes the mean of the two middle wages.
- **Annual only** (``WAGE_UNIT_OF_PAY = 'Year'``, 91-93% of Georgia certified
  positions a year): hourly, monthly, weekly and bi-weekly offers are excluded and
  pinned (``EXPECTED_EXCLUDED``), not annualized - annualizing needs hours the
  LCA does not state (part-time positions exist).
- **§4b** (impossible values, masked and pinned): an annual offer below
  $15,080 (the $7.25 federal minimum for a 2,080-hour year - a part-time
  position states an hourly rate), and an annual offer below the annual
  prevailing wage on the same LCA (both per year) - the employer must pay at
  least the higher of the actual and the prevailing wage (20 CFR 655.731), so
  DOL cannot certify it. One Georgia LCA is masked (FY2021: $240,000 against
  its own $264,181 annual prevailing wage - internally inconsistent, whichever
  field is wrong); none falls below $15,080 (the lowest certified Georgia
  annual offer is $15,080, equal to its own prevailing wage). Extreme but
  conceivable offers are PRESERVED and documented: about 150 certified Georgia
  LCAs offer $500,000-$1.7 million a year, 15 of them about ten times their
  prevailing wage (plausibly a typed extra digit, but not provably wrong).
  Dropping those 15 would move a few published medians slightly; the run
  measures which (``tenfold_effect``) and the limitations state it.
- **Rounding**: medians to the cent.

Quality checks (§15b; ``_wage_shared.wage_quality_checks``): complete grids and
no year gaps; counts never NULL; the median NULL exactly where N = 0; every
published median in [$15,080, $2,000,000]; the occupation parts' N and
applications sum to ``all``; the ``all`` median lies between the smallest and
largest part median; county N reconciles to the state N up to the unplaced
positions; the Georgia row pinned per year (median, N, applications).

Usage:
    uv run python -m src.etl.immigration.dol_oflc.h1b_wage_offers.transform
"""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path

import polars as pl

from src.etl.immigration._grid import ALL
from src.etl.immigration.dol_oflc import _wage_shared as ws
from src.etl.immigration.dol_oflc.h1b_lca_positions import transform as sibling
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

TOPIC = "h1b_wage_offers"
# Documentation only: the checksum table names ../h1b_lca_positions/ files.
BRONZE_DIR = Path("data/bronze/immigration/dol_oflc/h1b_wage_offers")
GOLD_DIR = Path("data/gold/immigration/h1b_wage_offers")
SOURCE_URL = sibling.SOURCE_URL

WAGE_RAW_COL, UNIT_COL, PW_RAW_COL, PW_UNIT_COL = sibling.WAGE_COLUMNS
CASE_COL = "CASE_NUMBER"
ANNUAL = "Year"
# $7.25 federal minimum wage x 2,080 hours: no full-time annual offer is lower.
FEDERAL_MINIMUM_ANNUAL = 15_080.0
# The plausibility ceiling every published cell's median must stay under (the
# largest certified Georgia annual offer so far is about $1.7 million).
WAGE_CEILING = 2_000_000.0
# Offers at or above this are "extreme": preserved, counted in limitations.
EXTREME_OFFER = 500_000.0

CATEGORICAL = "occupation_group"
CATEGORICAL_VALUES: list[str] = sibling.OCCUPATION_GROUP_VALUES
YEARS: list[int] = list(sibling.FISCAL_YEARS)

KEY = "median_annual_wage_offer"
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

# Certified LCAs excluded per fiscal year, measured on the bronze: year ->
# (LCAs paid per another unit, their certified positions, LCAs masked by §4b,
# their positions). A drift stops the run.
EXPECTED_EXCLUDED: dict[int, tuple[int, int, int, int]] = {
    2020: (976, 1_724, 0, 0),
    2021: (983, 1_916, 1, 1),
    2022: (1_334, 2_577, 0, 0),
    2023: (985, 1_707, 0, 0),
    2024: (1_179, 2_177, 0, 0),
    2025: (1_315, 2_320, 0, 0),
    2026: (964, 1_513, 0, 0),
}

# The Georgia row (state, occupation_group 'all') per fiscal year: (median
# annual offer, positions, LCAs). Measured on the bronze; a drift stops the run
# and fails the contract check.
EXPECTED_STATE: dict[int, tuple[float, int, int]] = {
    2020: (87_194.0, 23_125, 18_044),
    2021: (90_000.0, 24_853, 16_724),
    2022: (94_203.0, 28_818, 20_910),
    2023: (100_000.0, 23_552, 18_973),
    2024: (103_000.0, 23_529, 20_127),
    2025: (106_000.0, 23_981, 19_826),
    2026: (112_000.0, 15_803, 13_516),
}

# =============================================================================
# 2. Wage rows
# =============================================================================


def _num(col: str) -> pl.Expr:
    return (
        pl.col(col)
        .cast(pl.Utf8)
        .str.strip_chars()
        .str.replace_all(r"[$,]", "")
        .cast(pl.Float64, strict=False)
    )


def _pw_is_annual() -> pl.Expr:
    return pl.col(PW_UNIT_COL).str.strip_chars() == ANNUAL


def prepare_wage_applications(
    manifest: TransformManifest, facts: dict
) -> tuple[pl.DataFrame, dict]:
    """The sibling's Georgia LCAs, filtered to the wages the median is over."""
    apps = sibling.prepare_applications(
        manifest,
        facts,
        extra_columns=[*sibling.WAGE_COLUMNS, CASE_COL, "_decision_date"],
    )
    below_pw = _pw_is_annual() & (pl.col("_wage") < _num(PW_RAW_COL) - 0.005)
    kept, wage_facts = ws.select_wage_applications(
        apps,
        manifest,
        wage_raw_col=WAGE_RAW_COL,
        unit_col=UNIT_COL,
        unit=ANNUAL,
        floor=FEDERAL_MINIMUM_ANNUAL,
        floor_reason="annual wage offer below $15,080 ($7.25 x 2,080 hours, the "
        "federal minimum for a full-time year)",
        extra_masks=[
            (
                "annual wage offer below the annual prevailing wage on the same "
                "LCA (20 CFR 655.731: DOL cannot certify it)",
                below_pw.fill_null(False),
            ),
        ],
        expected=EXPECTED_EXCLUDED,
    )
    reconcile_to_sibling(wage_facts)
    wage_facts["placement_in_table"] = ws.placement_in_table(facts, kept, CASE_COL)
    wage_facts["extreme_offers"] = extreme_offers(kept)
    end = date.fromisoformat(_partial(facts)["window_end"])
    wage_facts["partial_window"] = ws.partial_window_bias(
        kept, ws.MEDIAN, sibling.PARTIAL_YEAR, (end.month, end.day)
    )
    ws.demote_unpublished_categoricals(manifest, [CATEGORICAL])
    return kept, wage_facts


def _is_tenfold() -> pl.Expr:
    """An extreme offer about ten times (>= 9.5x) its own annual prevailing wage."""
    return (
        (pl.col("_wage") >= EXTREME_OFFER)
        & _pw_is_annual()
        & (pl.col("_wage") >= 9.5 * _num(PW_RAW_COL))
    ).fill_null(False)


def extreme_offers(kept: pl.DataFrame) -> dict:
    """Offers >= EXTREME_OFFER a year: preserved (§4b), counted for the prose."""
    pw = _num(PW_RAW_COL)
    extreme = kept.filter(pl.col("_wage") >= EXTREME_OFFER)
    tenfold = extreme.filter(_is_tenfold())
    return {
        "threshold": EXTREME_OFFER,
        "lcas": extreme.height,
        "positions": int(extreme["_certified"].sum()),
        "max_offer": float(kept["_wage"].max()),
        "about_ten_times_prevailing_wage": [
            {
                "fiscal_year": int(r["year"]),
                "case_number": r[CASE_COL],
                "offer": r["_wage"],
                "prevailing_wage": float(r["_pw"]),
                "occupation_group": r[CATEGORICAL],
            }
            for r in tenfold.with_columns(pw.alias("_pw"))
            .sort("year", CASE_COL)
            .iter_rows(named=True)
        ],
    }


def tenfold_effect(kept: pl.DataFrame, gold: pl.DataFrame) -> list[dict]:
    """Published medians that would change if the about-tenfold offers went.

    They are preserved (§4b: not provably wrong); this measures, rather than
    asserts, how far they reach: every cell of ``gold`` whose median differs
    when the same gold is built without them.
    """
    without = build_gold(kept.filter(~_is_tenfold()))
    key = [pl.col("county_fips").fill_null("state").alias("_geo"), "year", CATEGORICAL]
    joined = gold.select(*key, KEY).join(
        without.select(*key, pl.col(KEY).alias("_without")),
        on=["_geo", "year", CATEGORICAL],
        how="left",
    )
    changed = joined.filter(pl.col(KEY).ne_missing(pl.col("_without")))
    return [
        {
            "fiscal_year": int(r["year"]),
            "county_fips": None if r["_geo"] == "state" else r["_geo"],
            CATEGORICAL: r[CATEGORICAL],
            "median": r[KEY],
            "median_without": r["_without"],
        }
        for r in changed.sort("year", "_geo", CATEGORICAL).iter_rows(named=True)
    ]


def reconcile_to_sibling(wage_facts: dict) -> None:
    """Every certified position is either in the median or excluded (pinned)."""
    totals = sibling.georgia_totals()
    for year, tally in wage_facts["by_year"].items():
        pinned = totals[int(year)][0]
        if tally["certified_positions"] != pinned:
            raise ValueError(
                f"FY{year}: certified positions {tally['certified_positions']:,} "
                f"!= h1b_lca_positions' pinned Georgia total {pinned:,}"
            )


def unplaced_by_year(kept: pl.DataFrame) -> dict[int, tuple[int, int]]:
    """Per year: (positions, LCAs) with no county - state grain only."""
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
    aggs = ws.wage_aggs(ws.MEDIAN, "_wage", CASE_COL, KEY, N_COL, APPS_COL)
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
                f"FY{year}: {n:,} in the median + {excluded:,} excluded positions "
                f"!= {tally['certified_positions']:,} certified"
            )
    return observed


# =============================================================================
# 3. Contract prose, columns and quality checks
# =============================================================================


def _fmt_date(iso: str) -> str:
    return sibling._fmt_date(iso)


def _partial(facts: dict) -> dict:
    return facts["files"][f"FY{sibling.PARTIAL_YEAR}_Q3"]


def _mask_prose(wage_facts: dict) -> str:
    """The §4b exclusions, as counted in the run."""
    rows = wage_facts["masked_rows"]
    listed = "; ".join(
        f"FY{r['fiscal_year']}: ${r['wage']:,.0f} on "
        + ("1 position" if r["positions"] == 1 else f"{r['positions']} positions")
        for r in rows
    )
    return (
        "An annual offer below $15,080 (the federal minimum wage for a "
        "full-time year) or below the LCA's own annual prevailing wage is "
        "impossible for a certified LCA (20 CFR 655.731) and is excluded: "
        + (
            f"{len(rows)} "
            + ("LCA" if len(rows) == 1 else "LCAs")
            + f" ({listed}) - internally inconsistent, whichever field is wrong."
            if rows
            else "none exists."
        )
    )


def _money(v: float) -> str:
    return f"${v:,.0f}" if float(v).is_integer() else f"${v:,.2f}"


def _tenfold_effect_prose(extreme: dict) -> str:
    """How far the preserved about-tenfold offers reach, as measured in the run."""
    n = len(extreme["about_ten_times_prevailing_wage"])
    cells = extreme["tenfold_effect"]
    if not cells:
        return f"dropping those {n} would change no published median."

    def where(c: dict) -> str:
        if c["county_fips"] is not None:
            return f"county {c['county_fips']}"
        return "Georgia" if c[CATEGORICAL] == ALL else c[CATEGORICAL]

    listed = "; ".join(
        f"FY{c['fiscal_year']} {where(c)} {_money(c['median'])} -> "
        f"{_money(c['median_without'])}"
        for c in cells
    )
    return (
        f"dropping those {n} would change {len(cells)} published "
        + ("median" if len(cells) == 1 else "medians")
        + f" ({listed})."
    )


def _masked_positions_prose(wage_facts: dict) -> str:
    """The positions excluded as impossible (§4b), per year, for the N prose."""
    rows = wage_facts["masked_rows"]
    if not rows:
        return (
            "no annual offer is below $15,080 or below its LCA's own annual "
            "prevailing wage"
        )
    by_year: dict[int, int] = {}
    for r in rows:
        by_year[r["fiscal_year"]] = by_year.get(r["fiscal_year"], 0) + r["positions"]
    total = sum(by_year.values())
    years = "; ".join(f"FY{y}: {n:,}" for y, n in sorted(by_year.items()))
    return (
        f"minus the {total:,} "
        + ("position" if total == 1 else "positions")
        + " whose annual offer is impossible for a certified LCA - below $15,080 "
        f"or below the LCA's own annual prevailing wage ({years})"
    )


def build_limitations(facts: dict, wage_facts: dict, state: dict, gaps: dict) -> str:
    partial = _partial(facts)
    by_year = wage_facts["by_year"]
    shares = [
        t["other_unit_positions"] / t["certified_positions"] for t in by_year.values()
    ]
    medians = "; ".join(f"FY{y} ${w:,.0f}" for y, (w, _, _) in sorted(state.items()))
    extreme = wage_facts["extreme_offers"]
    tenfold = extreme["about_ten_times_prevailing_wage"]
    unplaced = "; ".join(
        f"FY{y}: {p:,} positions on {a} " + ("LCA" if a == 1 else "LCAs")
        for y, (p, a) in sorted(gaps.items())
        if p
    )
    return " ".join(
        [
            "Federal fiscal years (October 1 - September 30), not calendar years: "
            "`year` is the fiscal year of DOL's final determination on the labor "
            f"condition application (LCA). FY{sibling.PARTIAL_YEAR} is PARTIAL: "
            f"decisions through {_fmt_date(partial['window_end'])} only (DOL's "
            "cumulative Q3 file), and it holds the April-June cap-season filing "
            "wave; do not compare it with complete years. "
            + ws.partial_window_prose(
                wage_facts["partial_window"],
                ws.MEDIAN,
                sibling.PARTIAL_YEAR,
                lambda v: f"${v:,.0f}",
            ),
            "What the wage is: the annual wage the employer attested it will pay "
            "on a certified H-1B, H-1B1 or E-3 LCA (WAGE_RATE_OF_PAY_FROM - the "
            "bottom of the range where the LCA gives a range), which must be at "
            "least the higher of the employer's actual wage and the prevailing "
            "wage for the occupation and area (20 CFR 655.731). It is an offer "
            "on an application, not a worker's pay: an LCA is not a visa, many "
            "certified positions are never filled, and one worker can appear on "
            "several LCAs. The median is weighted by positions certified - each "
            "LCA's offer counts once per certified position - over the positions "
            "h1b_lca_positions counts as certified. "
            f"Georgia medians: {medians}.",
            "Annual offers only: LCAs paid per hour, month, week or two weeks "
            f"({min(shares):.0%}-{max(shares):.0%} of certified positions a year) "
            "are excluded, not converted - the LCA does not state the hours, and "
            "part-time positions exist; positions in the median plus positions "
            "excluded equal h1b_lca_positions' Georgia positions certified in "
            f"every year. {_mask_prose(wage_facts)} Very large "
            f"offers are kept as filed: {extreme['lcas']} certified Georgia LCAs "
            f"offer ${EXTREME_OFFER:,.0f} a year or more (up to "
            f"${extreme['max_offer']:,.0f}), {len(tenfold)} of them about ten "
            "times their prevailing wage (plausibly a typed extra digit, but not "
            f"provably wrong); {_tenfold_effect_prose(extreme)}",
            "Geography is the LCA's FIRST worksite, placed exactly as in "
            "h1b_lca_positions (DOL's county, corrected from the geocoded street "
            "address where certain or from county tax-parcel records at "
            "addresses the geocoder cannot match or places wrongly - for a few "
            "landmark sites a parcel found by owner name or map location and "
            "confirmed by an independent source - then by the "
            "certain-only ZIP "
            "rule; blank "
            "counties - most of the FY2025 fourth quarter - from the address or "
            "the ZIP's population-dominant county) - see that topic's limitations "
            "for the counts and risks. "
            + (
                "LCAs with no placeable county count in the state rows only "
                f"({unplaced}), so county positions sum to fewer than the state's "
                "in those years."
                if unplaced
                else "Every LCA has a county."
            ),
            "`occupation_group` uses h1b_lca_positions' groups (software "
            "developers, other computer and mathematical, architecture and "
            "engineering, management and business, education and health, "
            "other); county rows are totals ('all'). A county median may rest on "
            "one or two LCAs - read it with num_applications_with_wage. No "
            "suppression: rows are applications, not people, and DOL publishes "
            "each offer with the employer's name. A median is NULL only where no "
            "certified annual-wage position exists.",
        ]
    )


def build_columns(facts: dict, wage_facts: dict) -> list[dict]:
    """Contract column declaration - MUST follow STANDARD_COLUMNS minus detail_level."""
    partial = _partial(facts)
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2025,
            "description": (
                "Federal fiscal year (October 1 - September 30) of DOL's final "
                "determination on the LCA, NOT the calendar year. "
                f"FY{min(YEARS)}-FY{sibling.PARTIAL_YEAR}; "
                f"FY{sibling.PARTIAL_YEAR} is partial (decisions through "
                f"{_fmt_date(partial['window_end'])})."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit FIPS of the county of the LCA's first worksite. NULL on "
                "statewide rows. "
                + ws.county_placement_prose(
                    "h1b_lca_positions",
                    facts,
                    wage_facts["placement_in_table"],
                    "LCA",
                )
            ),
        },
        {
            "name": CATEGORICAL,
            "type": "string",
            "nullable": False,
            "validValues": CATEGORICAL_VALUES,
            "example": ALL,
            "label": "Occupation Group",
            "short_description": (
                "Occupation group of the position (from its SOC code), or all."
            ),
            "description": (
                "Occupation group of the LCA, from its SOC code, as in "
                "h1b_lca_positions: 'software_developers' (SOC 15-1252 and its "
                "2010 predecessors 15-1132/15-1133), "
                "'other_computer_mathematical' (the rest of SOC major group 15), "
                "'architecture_engineering' (17), 'management_business_finance' "
                "(11 and 13), 'education_health' (25, 29 and 31), 'other' (every "
                "other group); 'all' = every occupation. Statewide rows only; "
                "county rows are 'all'."
            ),
        },
        {
            "name": KEY,
            "type": "float64",
            "unit": "currency",
            "key_metric": True,
            "example": 109283.0,
            "label": "Median Annual Wage Offer (H-1B)",
            "short_description": (
                "Median annual wage offered on certified H-1B/H-1B1/E-3 LCA "
                "positions, in dollars."
            ),
            "description": (
                "Median annual wage (US dollars) offered on the LCA positions DOL "
                "certified in the fiscal year (WAGE_RATE_OF_PAY_FROM where "
                "WAGE_UNIT_OF_PAY = 'Year'; the bottom of an offered range), "
                "excluding offers impossible for a certified LCA (below $15,080 "
                "or below the LCA's own annual prevailing wage; see limitations), "
                "weighted by positions certified and rounded to the cent. At "
                "least the prevailing wage by rule; an offer on an application, "
                "not a worker's pay. Never sum or average medians across rows."
            ),
            "null_meaning": (
                "No certified LCA position in the cell has a valid annual wage "
                "offer - an annual offer not excluded as impossible "
                "(num_positions_with_wage is 0)."
            ),
        },
        {
            "name": N_COL,
            "type": "int64",
            "unit": "count",
            "metric_component": "denominator",
            "example": 24500,
            "label": "Positions in the Median",
            "short_description": (
                "Certified LCA positions with an annual wage - the median's N."
            ),
            "description": (
                "Number of LCA positions certified in the fiscal year with a "
                "valid annual wage offer - the N the median is taken over. Equals "
                "h1b_lca_positions' num_positions_certified minus the positions on "
                "LCAs paid per hour, month, week or two weeks, and "
                + _masked_positions_prose(wage_facts)
                + "."
            ),
        },
        {
            "name": APPS_COL,
            "type": "int64",
            "unit": "count",
            "example": 19000,
            "label": "LCAs in the Median",
            "short_description": (
                "Certified LCAs with an annual wage behind the median."
            ),
            "description": (
                "Number of distinct LCAs behind the median: those with at least "
                "one certified position and a valid annual wage offer (not "
                "excluded as impossible; see limitations). A small number "
                "means the median reflects few employers."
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
        stat=ws.MEDIAN,
        state_pins=state,
        unplaced=gaps,
        wage_bounds=(FEDERAL_MINIMUM_ANNUAL, WAGE_CEILING),
        wage_label="an annual wage offer in dollars",
    )


def emit_contract(facts: dict, wage_facts: dict, state: dict, gaps: dict) -> None:
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="H-1B Wage Offers",
        summary=(
            "Median annual wage offered on the H-1B, H-1B1 and E-3 positions the "
            "Labor Department certified for Georgia worksites each fiscal year, "
            "by county and occupation group."
        ),
        description=(
            "The median annual wage employers offered on the specialty-occupation "
            "positions (H-1B, H-1B1 Chile/Singapore and E-3 Australia) whose labor "
            "condition applications DOL's Office of Foreign Labor Certification "
            "certified for Georgia worksites, by federal fiscal year, weighted by "
            "positions certified: statewide by occupation group and by the county "
            "of the LCA's first worksite, with the positions and LCAs behind each "
            "median. The same LCAs as h1b_lca_positions, which counts the "
            "positions. From OFLC's LCA program disclosure data, FY2020 through "
            "the third quarter of FY2026."
        ),
        usage=(
            "Star-schema fact table. State rows (county_fips NULL) carry one row "
            "per occupation_group plus 'all'; county rows are totals ('all') on a "
            "complete 159-county grid. median_annual_wage_offer is a median: never "
            "sum or average it across rows. `year` is the federal fiscal year; the "
            "last year is partial. Read directly with DuckDB over Parquet."
        ),
        columns=build_columns(facts, wage_facts),
        source=(
            "U.S. Department of Labor, Employment and Training Administration, "
            "Office of Foreign Labor Certification: LCA program (H-1B, H-1B1, E-3) "
            "disclosure data (Performance Data), FY2020-FY2026 Q3"
        ),
        source_url=SOURCE_URL,
        update_frequency="quarterly",
        year_range=(min(YEARS), max(YEARS)),
        limitations=build_limitations(facts, wage_facts, state, gaps),
        quality_checks=build_quality_checks(state, gaps),
        # No suppression (exempt: rows are LCAs). Counts are complete and zeros
        # real; the median is NULL only where its N is 0.
        suppressed_to_null=False,
        zero_is_real=True,
        default_detail="states",
        search_aliases={
            "en": [
                "H-1B salaries",
                "H-1B pay",
                "software developer salaries",
                "tech worker pay",
                "work visa wages",
                "immigrant worker pay",
                "migrant worker pay",
                "immigration wage offers",
                "foreign worker pay",
                "salary offers",
            ],
            "es": [
                "salarios H-1B",
                "sueldos de programadores",
                "salarios de trabajadores extranjeros",
                "pago de visas laborales",
                "salarios de inmigrantes",
                "salarios de migrantes",
                "inmigración laboral",
                "ofertas salariales",
                "sueldos de tecnología",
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
        {str(y): {"positions": p, "lcas": a} for y, (p, a) in gaps.items()},
    )
    manifest.add_note(
        "sibling",
        "Georgia LCAs read through h1b_lca_positions.prepare_applications (same "
        "bronze, dedup, counting rule, pins, counties); its facts follow under "
        "their own keys.",
    )
    for key in sorted(facts):
        manifest.add_note(f"sibling_{key}", facts[key])


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    facts = sibling.new_facts()

    # 1. The sibling's Georgia LCAs, filtered to the wages in the median.
    kept, wage_facts = prepare_wage_applications(manifest, facts)
    gaps = unplaced_by_year(kept)

    # 2. Both grains (complete grids) over positions.
    combined = build_gold(kept)
    wage_facts["extreme_offers"]["tenfold_effect"] = tenfold_effect(kept, combined)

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

"""Transform DPH's HIV surveillance reports into hiv_new_diagnoses.

New HIV diagnoses (any stage) among Georgia residents in each calendar year
2019-2024, for Georgia and each of its 159 counties (county of residence at
diagnosis): the number of diagnoses and diagnoses per 100,000 residents, from
the Georgia Department of Public Health's annual "HIV Surveillance Summary
Report, Georgia".

Bronze: the shared directory ``data/bronze/health/dph/hiv_surveillance/``
(``topic-status.yaml`` ``bronze: [health/dph/hiv_surveillance]``): six PDF
reports, one per data year (structure doc there; catalog entry B4 of
``docs/health-data-sources.md``). The shared helper
``src/etl/health/dph/_hiv.py`` (shared with ``people_living_with_hiv``)
reads the reports: ``report_paths`` / ``report_lines``,
``parse_county_table`` (the county table with all four measures typed),
``district_county_sums``, ``find_table`` / ``read_state_table`` (Table 1)
and ``read_population_table``. This topic added to it, additively:
``resolve_county_fips``, ``per_100k``, ``check_district_sums``,
``null_rates_under_rule``, the shared sentences and column declarations, and
``shared_quality_checks`` / ``rate_rule_quality_check``. This file picks the
diagnoses columns, builds the Georgia row, checks and pins the figures, and
writes the diagnoses prose.

Measure-family verdict (§2a; the structure doc's Measure-Family Assessment,
SPLIT REQUIRED into two topics, this one family 1): one event, a new HIV
diagnosis of a Georgia resident in the year. The key metric is the rate;
``num_hiv_diagnoses`` is the count it is computed from (criterion 2). People
living with diagnosed HIV (prevalence, a different event) are the sibling
topic ``people_living_with_hiv``, read from the same county table.

Key metric (§4c): ``hiv_diagnoses_per_100k`` (``rate_per_population``), with
``num_hiv_diagnoses`` (``count``) as its only ``metric_component``
(numerator). DPH's rates are crude, diagnoses / population x 100,000 (the
Georgia rows reproduce exactly), so the count is the published numerator;
§4c flags a published numerator alone when the population is unpublished,
which changes no analysis (Data Talk compares rate values, WLS, unless a
denominator is tagged). The MIOV (modeled rates) and cancer (age-adjusted)
precedents leave it untagged for reasons that do not hold here, and the
sibling ``people_living_with_hiv`` tags its count the same way. No population
column is derived (a derived denominator is a known mishandled pattern) and
no ``pooled_rates``, so ``limitations`` and ``usage`` say rates cannot be
pooled across counties from this table and point to the Georgia row.

Design decisions (judgment items; the run report lists them):

1. **Rows: Georgia + 159 counties a year.** County rows come from the
   county table (Table 29 in 2019-2022, Table 35 in 2023-2024). District
   rows are not gold rows (district-only has no key; health data-model
   decision 2): they are recorded as filtered and used only to cross-check
   their counties (``_hiv.check_district_sums``: exact where no county is
   censored, within [k, 4k] for k censored counties; every district passes
   in every year for diagnoses).
2. **The Georgia row.** Count: Table 1's "Total" HIV diagnoses every year;
   in 2023-2024 the county table's "Georgia (Total)" row is checked equal to
   it. Rate: DPH's printed "Georgia (Total)" rate in 2023-2024. The
   2019-2022 reports print no state rate, so for those years the rate is
   **our calculation**: Table 1's count / the Georgia population the same
   report prints (its general-population table, Table 30 / 31, from OASIS)
   x 100,000, rounded to DPH's 0.1. Evidence that this is DPH's own
   denominator: the same calculation reproduces DPH's printed 2023 and 2024
   Georgia rates exactly (asserted), and in every year the populations the
   18 district rows imply (PWH N / PWH rate x 100,000, summed) agree with
   the population table within 0.05% (asserted; recorded on the manifest).
   ``limitations``, ``usage`` and the key metric's description say
   "our calculation". The state count is never derived from counties.
3. **Censoring is inherited.** ``<5`` (counts of 1-4) -> NULL count and
   rate; zero is printed 0 (rate 0.0) and stays a real zero
   (``zero_is_real=True``). No residual (Georgia minus counties, a district
   minus its published counties) is ever stored: the district check returns
   pass counts only (health CLAUDE.md, "never undo a publisher's
   suppression").
4. **One rate rule for every year** (``_hiv.null_rates_under_rule``). DPH's
   footnote 2 says "Rates are not calculated when the numerator is <12",
   and its 2019 methods page says such rates "have relative standard errors
   greater than 30% and are considered unreliable". The 2022-2024 reports
   follow it; the 2019-2021 reports print rates on counts of 5-11 anyway
   (32, 23 and 31 counties). Those rates are NULLed so every year follows
   DPH's stated rule and the set of counties with a rate does not jump in
   2022 (recorded with ``manifest.record_masked``; the counts stay). The
   2020 Upson County rate printed on a censored count (``<5``, 3.8, which
   reveals a count of about 1) is NULLed under the same rule, recorded
   separately. Both sets are pinned (``EXPECTED_*_COUNT_RATES``).
5. **Correctional facilities and Stewart County.** DPH includes people in
   correctional facilities and warns this may inflate rates where many
   inmates have HIV; footnote 4 ties most of Stewart County's cases to a
   federal immigration detention facility. Rates are preserved as published
   and the caveat leads ``limitations``. The highest county rate (Butts
   County, 2022; Butts also has the highest in 2023 and 2024) is pinned and
   named in the key metric's description.
6. **2020.** DPH: "Data for 2020 diagnoses should be interpreted with
   caution due to the impact of the COVID-19 pandemic on access to HIV
   testing" (Georgia 2,016 vs 2,504 in 2019). In the first sentence of
   ``limitations``.
7. **Not in gold.** The PWH columns (the sibling topic); Table 1's
   state-level splits by gender identity, race/ethnicity, age group and
   transmission category, and the late and stage 3 (AIDS) diagnoses: they
   publish counts and column percentages but no rate, so every such row
   would have a NULL key metric (a candidate state-level by-group topic,
   listed as a judgment item); the district tables (T9-T26 / T15-T32),
   Table 28 / 34 (late diagnoses by district and MSA) and the Atlanta MSA
   table.

PDF extraction (``_hiv.parse_county_table``, the sibling's design): rows
are the lines whose label is the state row, a district or a county and that
carry four values; the 18 districts in order, 159 distinct counties and the
state row first are checked there, and any unparsed four-value line inside
the table stops the run. This file also pins, per year, the table number,
the row count (177, or 178 with the state row) and the state row's
presence. Read-loss accounting: a PDF has no row count, so raw = candidate
row lines, parsed = rows emitted (a missed row stops the run instead), as in
``physicians_by_specialty``.

Dedup tie-break: a documented no-op. Each report is one data year and each
county appears once in it (asserted), so every key is built once; were a key
ever repeated, ``sort_col`` = the count keeps the published (non-NULL) row.

§4b masks: none. Every count is a non-negative integer and every rate a
non-negative number; nothing is impossible on its scale. Extreme but
conceivable, preserved and documented: Butts County 2022, 112.6 per
100,000 (30 diagnoses), the highest rate. (The rate-rule NULLs of decision 4 are a
harmonization to DPH's stated rule, not §4b, but are recorded the same way.)

Quality checks authored (§15b): the shared HIV checks (one Georgia row and
159 counties a year; a published count is never 1-4; zero count exactly when
the rate is 0; the Georgia row never censored; county counts never sum above
Georgia; year >= 2000; tract_geoid always NULL) plus the rate rule (a rate
exactly where the count is 0 or at least 12). No categorical, partition or
component shape remains.

Usage:
    uv run python -m src.etl.health.dph.hiv_new_diagnoses.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.health.dph import _hiv
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    HEALTH_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    HEALTH_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "hiv_new_diagnoses"
BRONZE_DIR = _hiv.BRONZE_DIR
GOLD_DIR = Path("data/gold/health/hiv_new_diagnoses")

# Report layout per data year (structure doc "Eras"): the era, the county
# table's printed number, and whether it opens with "Georgia (Total)".
REPORT_LAYOUT = {
    2019: ("table29_county_names", 29, False),
    2020: ("table29_county_names", 29, False),
    2021: ("table29_county_names", 29, False),
    2022: ("table29_co_names", 29, False),
    2023: ("table35_state_row", 35, True),
    2024: ("table35_state_row", 35, True),
}
YEARS = tuple(sorted(REPORT_LAYOUT))
SOURCE = (
    "Georgia Department of Public Health, HIV Epidemiology Unit, HIV "
    f"Surveillance Summary Report, Georgia, {YEARS[0]}-{YEARS[-1]} (annual PDF "
    "reports, from the enhanced HIV/AIDS Reporting System, eHARS): the county "
    "table (Table 29 in 2019-2022, Table 35 in 2023-2024), Table 1 and the "
    "general population table, as retrieved 2026-10-24"
)
YEARS_TEXT = f"{YEARS[0]}-{YEARS[-1]}"
# Table 1 every year: its Total row opens with the year's HIV diagnoses.
TABLE_1_TITLE = ("TABLE1.", "HIVDIAGNOSES", "LATEDIAGNOSES")
# Population-implied check tolerance: district implied populations vs the
# report's population table (observed within 0.003% every year).
POPULATION_TOLERANCE = 0.0005

# Values the prose quotes, pinned so a re-pull cannot leave them stale.
STATE_COUNTS = {2019: 2504, 2020: 2016, 2021: 2412, 2022: 2575, 2023: 2442, 2024: 2485}
STATE_RATES = {2019: 23.6, 2020: 18.8, 2021: 22.3, 2022: 23.6, 2023: 22.1, 2024: 22.2}
HIGHEST_RATE = {"county_fips": "13035", "year": 2022, "num": 30, "rate": 112.6}
FULTON_2024 = {"county_fips": "13121", "year": 2024, "num": 481, "rate": 44.1}
# Rate-rule NULLs per year (decision 4): rates printed on counts of 5-11, and
# the one rate printed on a censored count (2020 Upson).
EXPECTED_SMALL_COUNT_RATES = {2019: 32, 2020: 23, 2021: 31}
EXPECTED_CENSORED_COUNT_RATES = [(2020, "13293")]  # Upson County, "<5" with 3.8

# =============================================================================
# 2. Gold schema
# =============================================================================

COUNT = "num_hiv_diagnoses"
KEY_METRIC = "hiv_diagnoses_per_100k"
METRIC_COLUMNS = [COUNT, KEY_METRIC]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    COUNT: pl.Int64,
    KEY_METRIC: pl.Float64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid"]
DEDUP_KEYS = {"county": ["year", "county_fips"], "state": ["year"]}

# =============================================================================
# 3. Contract prose
# =============================================================================

TITLE = "New HIV Diagnoses"
SUMMARY = (
    f"New HIV diagnoses per 100,000 residents and diagnoses, Georgia and its "
    f"159 counties, {YEARS_TEXT} (Georgia DPH HIV surveillance)."
)
DESCRIPTION = (
    "New HIV diagnoses (any stage, including people first diagnosed at stage "
    "3, AIDS) among Georgia residents in each calendar year "
    f"{YEARS_TEXT}, for Georgia and each of its 159 counties (the county of "
    "residence at diagnosis): the number of diagnoses and diagnoses per "
    "100,000 residents, from the Georgia Department of Public Health's annual "
    "HIV Surveillance Summary Reports. DPH censors counts of 1 to 4 and "
    "calculates no rate under 12 diagnoses."
)
# Must end early: Data Talk reads `limitations` only up to the last full stop
# before character 500, and this sentence, the censoring sentence and the
# correctional sentence must all fit (checked in _check_data_talk_cut()).
LEAD_SENTENCE = (
    "New HIV diagnoses by county of residence; 2020 is low because COVID-19 "
    "cut HIV testing, and the Georgia rate for 2019-2022 is our calculation."
)
RATE_RULE_SENTENCE = (
    "Most counties have fewer than 12 diagnoses in a year, so no rate; DPH's "
    "2019-2021 reports printed rates on counts of 5 to 11 anyway, and those "
    "are NULL here too, so every year follows the same rule."
)
STATE_ROW_SENTENCE = (
    "The Georgia row's count is DPH's statewide total (Table 1); its rate is "
    "DPH's for 2023-2024, and for 2019-2022, when DPH printed no state rate, "
    "it is our calculation: the count divided by the Georgia population the "
    "same report prints (OASIS), x 100,000, which reproduces DPH's 2023 and "
    "2024 rates exactly."
)
LIMITATIONS = " ".join(
    [
        LEAD_SENTENCE,
        _hiv.CENSORING_SENTENCE,
        _hiv.CORRECTIONAL_SENTENCE,
        RATE_RULE_SENTENCE,
        STATE_ROW_SENTENCE,
        _hiv.COUNTY_GAP_SENTENCE,
        "Rates are crude (diagnoses per 100,000 residents of all ages), not "
        "age-adjusted, and cannot be pooled or averaged across counties from "
        "this table (no county population is published): use the Georgia row "
        "for the state.",
        "A diagnosis depends on testing, so diagnoses are not new infections. "
        "Each year is as DPH's report for that year published it (DPH waits "
        "for late reports before publishing); later reports are not used to "
        "revise earlier years.",
        "DPH's statewide splits by gender identity, race and ethnicity, age "
        "and transmission category, and its late and stage 3 (AIDS) "
        "diagnoses, are not in this table (they carry no rates); people "
        "living with diagnosed HIV are the separate topic "
        "people_living_with_hiv. tract_geoid is always NULL.",
    ]
)
USAGE = (
    f"Compare counties, or follow one county or Georgia over {YEARS_TEXT}, "
    f"with {KEY_METRIC} (NULL where DPH calculates no rate: 1 to 11 "
    "diagnoses, or a censored count). For Georgia use the state row "
    "(county_fips NULL): never add or average county rates (no county "
    f"population is published), and county {COUNT} values do not add up to "
    "it. The Georgia rate for 2019-2022 is our calculation from DPH's own "
    "count and population; 2023-2024 are DPH's. Read 2020 with caution "
    "(COVID-19 disrupted testing). Counties with prisons or the Stewart "
    "County immigration detention facility can have inflated rates. Read "
    "directly with DuckDB over Parquet."
)

_RATE_NULL = (
    "No rate: DPH calculates none under 12 diagnoses, so the county had 1 to "
    f"11 (or a censored 1 to 4, {COUNT} NULL). The 2019-2021 rates DPH "
    "printed on 5 to 11 are NULL here too, so every year follows the same "
    "rule. Never a zero."
)
_COUNT_NULL = (
    "Censored by DPH: the county had 1 to 4 new diagnoses (printed '<5'). "
    "Never a zero, and never backed out of a total."
)

COLUMNS = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2024,
        "description": (
            f"Calendar year of HIV diagnosis ({YEARS_TEXT}), each year as "
            "published in DPH's HIV Surveillance Summary Report for that year."
        ),
    },
    _hiv.county_fips_declaration(),
    _hiv.tract_geoid_declaration(),
    {
        "name": COUNT,
        "type": "int64",
        "unit": "count",
        "metric_component": "numerator",
        "label": "New HIV Diagnoses",
        "example": FULTON_2024["num"],
        "null_meaning": _COUNT_NULL,
        "description": (
            "Number of people newly diagnosed with HIV in the year (any stage) "
            "whose address at diagnosis was in the county, or in Georgia on "
            "the state row, as DPH publishes it. DPH censors 1 to 4 (printed "
            "'<5'; NULL here); a published 0 is a real zero. Georgia row: "
            "Table 1's statewide total (the county table's 'Georgia (Total)' "
            "row in 2023-2024 is equal to it). County values add up only where "
            "none is NULL, and even then fall short of the Georgia row: some "
            "cases are assigned to no county."
        ),
    },
    {
        "name": KEY_METRIC,
        "type": "float64",
        "unit": "rate_per_population",
        "key_metric": True,
        "label": "New HIV Diagnoses per 100,000",
        "example": FULTON_2024["rate"],
        "null_meaning": _RATE_NULL,
        "short_description": (
            "New HIV diagnoses per 100,000 residents in the year (crude). NULL "
            "under 12 diagnoses (DPH's rule; the rates DPH's 2019-2021 reports "
            "printed on 5-11 are removed). Georgia 2019-2022: our calculation "
            "from DPH's count and population."
        ),
        "description": (
            "New HIV diagnoses per 100,000 residents in the year, crude (all "
            "ages, not age-adjusted), over DPH's population estimate for the "
            "same year (OASIS), rounded to 0.1. County rows: DPH's printed "
            "rate, published only where the county had 0 (rate 0.0) or at "
            "least 12 diagnoses. Georgia row: DPH's printed rate in "
            "2023-2024; in 2019-2022, when the reports print no state rate, "
            "our calculation: Table 1's count / the Georgia population the "
            "same report prints x 100,000 (the same calculation reproduces "
            "DPH's 2023 and 2024 Georgia rates exactly). Rates never add or "
            "average across counties and no county population is published "
            "to weight them: the Georgia row is the statewide rate. "
            "Correctional facilities can inflate a county's rate. The highest "
            f"is {HIGHEST_RATE['rate']} (Butts County, 13035, "
            f"{HIGHEST_RATE['year']}: {HIGHEST_RATE['num']} diagnoses), "
            "preserved as published."
        ),
    },
]

# =============================================================================
# 4. Pipeline steps
# =============================================================================


def _county_table(year: int, path: Path, lines: list[str]) -> tuple[pl.DataFrame, int]:
    """The county table (shape pinned for the year) and its candidate row lines."""
    _era, table_number, has_state_row = REPORT_LAYOUT[year]
    # 2023-2024 repeat the title on every page of the table: take the first.
    titles = [
        t
        for t in _hiv.table_titles(lines)
        if t.number == table_number and "DISTRICTANDCOUNTY" in t.text
    ]
    if not titles or str(year) not in titles[0].text:
        raise ValueError(
            f"{path.name}: Table {table_number} title naming {year} not found"
        )
    title = titles[0]
    table = _hiv.parse_county_table(lines, year)
    rows = table.rows
    states = rows.filter(pl.col("level") == "state").height
    expected = _hiv.NUM_GEORGIA_COUNTIES + len(_hiv.DISTRICT_IDS) + int(has_state_row)
    if rows.height != expected or states != int(has_state_row):
        raise ValueError(
            f"{path.name}: {rows.height} rows ({states} state), expected {expected}"
        )
    if table.first_line < title.line:
        raise ValueError(f"{path.name}: county rows start above the Table title")
    rows = rows.with_columns(pl.lit(year, dtype=pl.Int32).alias("year"))
    return rows, table.candidate_lines


def _state_row(
    year: int, lines: list[str], rows: pl.DataFrame, manifest: TransformManifest
) -> dict:
    """Georgia's count (Table 1) and rate (printed, or our calculation)."""
    title = _hiv.find_table(lines, f"{year} Table 1", (*TABLE_1_TITLE, str(year)))
    first = _hiv.read_state_table(lines, title)[0]
    if title.number != 1 or first.label != "Total":
        raise ValueError(
            f"{year}: Table 1 is #{title.number}, first row {first.label!r}"
        )
    total = _hiv.parse_count(first.tokens[0])
    pop_title, population = _hiv.read_population_table(lines)
    if str(year) not in pop_title.text:
        raise ValueError(f"{year}: population table title does not name {year}")
    calculated = _hiv.per_100k(total, population["Total"])
    note = {
        "table_1_total": total,
        "population_table": pop_title.number,
        "population": population["Total"],
        "calculated_rate": calculated,
    }
    printed = rows.filter(pl.col("level") == "state")
    if printed.height:
        p = printed.row(0, named=True)
        note |= {"printed_count": p["diagnoses_n"], "printed_rate": p["diagnoses_rate"]}
        if p["diagnoses_n"] != total or p["diagnoses_rate"] != calculated:
            raise ValueError(
                f"{year}: Georgia (Total) {p['diagnoses_n']} / {p['diagnoses_rate']} "
                f"vs Table 1 {total} / calculated {calculated}"
            )
        rate, note["rate_source"] = p["diagnoses_rate"], "printed (Georgia (Total))"
    else:
        rate, note["rate_source"] = (
            calculated,
            "our calculation (no state rate printed)",
        )
    manifest.notes.setdefault("state_rows", {})[str(year)] = note
    return {"year": year, COUNT: total, KEY_METRIC: rate, "detail_level": "state"}


def _cross_checks(
    year: int, rows: pl.DataFrame, state_count: int, manifest: TransformManifest
) -> None:
    """Districts vs counties, the implied population, the unassigned gap."""
    districts = _hiv.check_district_sums(
        _hiv.district_county_sums(rows, "diagnoses"), "diagnoses"
    )
    # District PWH counts are hundreds to thousands (never censored) and rates
    # print to 0.1, so N / rate x 100,000 summed over the 18 districts gives
    # the population DPH divided by, to within about 0.05%.
    district_rows = rows.filter(pl.col("level") == "district")
    if district_rows["pwh_n"].null_count() or district_rows["pwh_rate"].null_count():
        raise ValueError(f"{year}: a district PWH count or rate is not printed")
    implied = float(
        (district_rows["pwh_n"] * _hiv.PER_100K / district_rows["pwh_rate"]).sum()
    )
    population = manifest.notes["state_rows"][str(year)]["population"]
    rel = abs(implied - population) / population
    if rel > POPULATION_TOLERANCE:
        raise ValueError(
            f"{year}: district-implied population {implied:,.0f} vs population "
            f"table {population:,} ({rel:.4%})"
        )
    district_sum = int(district_rows["diagnoses_n"].sum())
    if district_sum > state_count:
        raise ValueError(f"{year}: districts sum {district_sum} > Georgia")
    manifest.notes.setdefault("cross_checks", {})[str(year)] = {
        "districts_vs_counties": districts,
        "district_implied_population": round(implied),
        "population_table": population,
        "implied_vs_table_rel_diff": round(rel, 6),
        "district_sum": district_sum,
        "georgia_minus_districts_unassigned": state_count - district_sum,
    }


def read_report(year: int, path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """One report's Georgia row and 159 county rows (``county_name`` still)."""
    lines = _hiv.report_lines(path)
    rows, candidates = _county_table(year, path, lines)
    # A PDF has no row count: raw = candidate row lines, parsed = rows kept
    # (an unparsed four-value line in the table stops the run instead).
    manifest.record_read_loss(year, path.name, candidates, rows.height)
    manifest.record_file(
        path,
        year,
        REPORT_LAYOUT[year][0],
        rows.height,
        ["label", "HIV Diagnoses N", "HIV Diagnoses Rate/100,000", "PWH N", "PWH Rate"],
    )
    manifest.record_bronze(year, rows.height)
    levels = dict(rows.group_by("level").len().sort("level").iter_rows())
    manifest.notes.setdefault("county_table_extraction", {})[path.name] = {
        "year": year,
        "era": REPORT_LAYOUT[year][0],
        "table": REPORT_LAYOUT[year][1],
        "rows_by_level": levels,
        "rate_markers": sorted(
            set(
                rows.filter(pl.col("diagnoses_rate_not_calculated"))[
                    "diagnoses_rate_raw"
                ]
            )
        ),
    }
    state = _state_row(year, lines, rows, manifest)
    # Table 1's Total row is read too: it is the Georgia row's source.
    manifest.record_bronze(year, 1)
    _cross_checks(year, rows, state[COUNT], manifest)

    # District rows: no key in gold (cross-checks only); the printed Georgia
    # row (2023-2024) is replaced by the Table 1 row it was checked against.
    manifest.record_filtered(
        year,
        len(_hiv.DISTRICT_IDS),
        "public health district rows: no key in gold (cross-checks only)",
    )
    if levels.get("state"):
        manifest.record_filtered(
            year, 1, "county-table Georgia (Total) row: equal to Table 1, kept once"
        )
    counties = rows.filter(pl.col("level") == "county").select(
        "year",
        "county_name",
        pl.col("diagnoses_n").alias(COUNT),
        pl.col("diagnoses_rate").alias(KEY_METRIC),
        pl.lit("county").alias("detail_level"),
    )
    state_df = pl.DataFrame(
        [state],
        schema={
            "year": pl.Int32,
            COUNT: pl.Int64,
            KEY_METRIC: pl.Float64,
            "detail_level": pl.Utf8,
        },
    )
    return pl.concat([counties, state_df], how="diagonal")


def build_gold(manifest: TransformManifest) -> pl.DataFrame:
    """Every report -> keyed rows, deduplicated, geography nulled."""
    paths = _hiv.report_paths()
    if tuple(paths) != YEARS:
        raise ValueError(f"Report years {tuple(paths)} != pinned {YEARS}")
    rows = pl.concat(
        [read_report(year, path, manifest) for year, path in paths.items()],
        how="diagonal",
    )
    counties = _hiv.resolve_county_fips(
        rows.filter(pl.col("detail_level") == "county"), manifest
    )
    keyed = pl.concat(
        [counties, rows.filter(pl.col("detail_level") == "state")], how="diagonal"
    ).with_columns(pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"))
    combined = pl.concat(
        harmonize_columns(
            [keyed.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: a no-op by construction (one report per year, each county
    # once in it); were a key ever repeated, keep the published count.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col=COUNT)
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    return combined.sort("year", "county_fips", nulls_last=False)


def _null_rates_under_rule(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Decision 4: DPH's <12 rate rule applied to every year (pinned counts)."""
    # A NULL county count is always a printed "<5" (the strict parse admits
    # nothing else), so it marks the censored rows.
    flagged = df.with_columns(
        (pl.col(COUNT).is_null() & pl.col("county_fips").is_not_null()).alias(
            "_censored"
        )
    )
    small = flagged.filter(
        pl.col(COUNT).is_between(1, _hiv.RATE_MIN_COUNT - 1)
        & pl.col(KEY_METRIC).is_not_null()
    )
    censored = flagged.filter(pl.col("_censored") & pl.col(KEY_METRIC).is_not_null())
    found_small = dict(small.group_by("year").len().sort("year").iter_rows())
    found_censored = censored.select("year", "county_fips").sort("year").rows()
    if (
        found_small != EXPECTED_SMALL_COUNT_RATES
        or found_censored != EXPECTED_CENSORED_COUNT_RATES
    ):
        raise ValueError(
            f"Rate-rule masks moved: counts of 5-11 with a rate {found_small}, "
            f"censored counts with a rate {found_censored}. Update the "
            "EXPECTED_*_COUNT_RATES pins and the prose."
        )
    masked = _hiv.null_rates_under_rule(
        flagged, COUNT, KEY_METRIC, manifest, censored_col="_censored"
    )
    return masked.drop("_censored")


def check_documented_values(gold: pl.DataFrame) -> None:
    """Stop if a value the prose quotes moved (state rows, Fulton, top rate)."""
    state = gold.filter(pl.col("county_fips").is_null())
    counts = dict(state.select("year", COUNT).iter_rows())
    rates = dict(state.select("year", KEY_METRIC).iter_rows())
    pins = {
        "county_fips": "county_fips",
        "year": "year",
        "num": COUNT,
        "rate": KEY_METRIC,
    }
    counties = gold.filter(pl.col("county_fips").is_not_null()).select(
        pl.col(col).alias(key) for key, col in pins.items()
    )
    fulton = counties.filter(
        (pl.col("county_fips") == FULTON_2024["county_fips"])
        & (pl.col("year") == FULTON_2024["year"])
    ).to_dicts()
    top = counties.sort("rate", descending=True, nulls_last=True).row(0, named=True)
    if (
        counts != STATE_COUNTS
        or rates != STATE_RATES
        or fulton != [FULTON_2024]
        or top != HIGHEST_RATE
    ):
        raise ValueError(
            f"Documented values moved: Georgia counts {counts}, rates {rates}, "
            f"Fulton 2024 {fulton}, highest rate {top}. Update the pins and the "
            "prose."
        )


def _check_data_talk_cut() -> None:
    """Data Talk's narrator keeps `limitations` only up to the last full stop
    before character 500 (`src/datatalk/answerer._truncate_at_sentence`, not
    imported here: it pulls in the API). The must-see caveats must survive it."""
    cut = LIMITATIONS[:500]
    kept = cut[: cut.rfind(".") + 1] if len(LIMITATIONS) > 500 else LIMITATIONS
    missing = [
        phrase
        for phrase in ("COVID-19", "our calculation", "'<5'", "correctional facilities")
        if phrase not in kept
    ]
    if missing:
        raise ValueError(
            f"Data Talk's 500-character cut of limitations drops {missing}; "
            "shorten LEAD_SENTENCE (or the shared _hiv sentences)."
        )


def emit_contract() -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    _check_data_talk_cut()
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=DESCRIPTION,
        title=TITLE,
        summary=SUMMARY,
        columns=COLUMNS,
        source=SOURCE,
        source_url=_hiv.SOURCE_URL,
        update_frequency="annual",
        year_range=(YEARS[0], YEARS[-1]),
        limitations=LIMITATIONS,
        usage=USAGE,
        quality_checks=[
            *_hiv.shared_quality_checks(COUNT, KEY_METRIC),
            _hiv.rate_rule_quality_check(COUNT, KEY_METRIC),
        ],
        # DPH censors 1-4 ("<5") and calculates no rate under 12: NULL means
        # withheld. A printed 0 is a real zero (rate 0.0).
        suppressed_to_null=True,
        zero_is_real=True,
        search_aliases={
            "en": [
                "new HIV cases",
                "HIV infections",
                "newly diagnosed HIV",
                "HIV incidence",
                "AIDS cases",
                "stage 3 HIV",
                "HIV surveillance",
                "infectious disease",
                "DPH HIV report",
            ],
            "es": [
                "nuevos casos de VIH",
                "infecciones por VIH",
                "diagnósticos de VIH",
                "enfermedades infecciosas",
                "casos de SIDA",
                "incidencia de VIH",
                "vigilancia del VIH",
                "enfermedad infecciosa",
                "VIH etapa 3",
            ],
        },
    )


# =============================================================================
# 5. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    _hiv.require_pdftotext()
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    manifest.add_note(
        "not_in_gold",
        {
            "PWH N and rate": (
                "people living with HIV: the sibling topic people_living_with_hiv"
            ),
            "district rows": (
                "no key in gold (health data-model decision 2); cross-checks only"
            ),
            "Table 1 splits (gender identity, race/ethnicity, age, transmission), "
            "late and stage 3 diagnoses": (
                "state-level counts and column % with no rate (NULL key metric); "
                "candidate state-level by-group topic"
            ),
            "district tables, Table 28/34, Atlanta MSA table": (
                "district/MSA grain, no key"
            ),
        },
    )

    combined = build_gold(manifest)
    combined = _null_rates_under_rule(combined, manifest)
    check_documented_values(combined)

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(combined, required_non_null=["year"])

    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    emit_contract()

    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {combined.height} rows")


if __name__ == "__main__":
    main()

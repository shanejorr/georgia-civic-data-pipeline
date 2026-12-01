"""Transform certified_personnel_compensation to gold.

Source: Governor's Office of Education and Workforce Strategy (GOEWS,
formerly GOSA) — Certified Personnel
report, compiled from local school systems' Certified/Classified Personnel
Information (CPI) submissions. This topic is ONE OF THREE SIBLINGS produced by
the education §2a restructure (2026-07) that retired the single
`certified_personnel` topic and split its 27 mixed-unit measurement labels
into unit-homogeneous fact tables. All three siblings read the SAME retired
bronze directory (`data/bronze/education/gosa/certified_personnel/`, 15 CSVs,
school years 2010-11 through 2024-25) through the shared reader in
`src/etl/education/gosa/_certified_personnel_shared.py` (the
`enrollment_by_subgroup_programs` shared-bronze precedent):

    * `certified_personnel_composition` — the 17 pure headcount labels
      (certificate level, certification status, gender, employment status,
      race/ethnicity) as staff-attribute axes, long shape.
    * `certified_personnel_experience` — the 6 `Years Experience` labels
      (5 band headcounts + the mean), wide shape.
    * `certified_personnel_compensation` (THIS TOPIC) — the 4 `Positions`
      labels, wide shape.

Gold shape: one row per (year, district_code, school_code, employee_type)
with the four bronze `Positions` labels pivoted to columns — `Number` ->
`fte_positions`, `Average Annual Salary` -> `avg_annual_salary`, `Average
Daily Salary` -> `avg_daily_salary`, `Average Contract Days` ->
`avg_contract_days`. The four form one measure family (§2a): the salary /
contract-day figures are entity-level averages over the SAME positions the
FTE count measures — `avg_annual_salary` is the headline metric,
`avg_daily_salary` / `avg_contract_days` are same-event variants, and
`fte_positions` is the N behind the averages.

Design decisions (carried from the retired single-topic transform where the
underlying facts were verified across all 14 bronze files, plus split-time
verification; every fact below re-verified on the 15th file, 2024-25, on
2026-10-24):

- **Shared bronze mechanics live in `_certified_personnel_shared.py`**: the
  two near-identical eras (Era 1 2023-2025 adds `#RPT_NAME` asserted constant
  + `GRADES_SERVED_DESC` dropped; Era 2 2011-2022 bare 9-column schema), the
  `ALL`-sentinel -> NULL-before-zfill geography translation, the
  detail-level derivation, the employee-type recode, and the numeric cast.
  This transform filters the combined long frame to
  `DATA_CATEGORY == 'Positions'`, maps the four labels to gold column names
  (recording the map on the manifest with the "99999999" unmapped sentinel
  BEFORE pivoting, so `manifest.write()`'s unmapped guard still applies), and
  pivots. The ~2.9M rows belonging to the sibling families are recorded as
  filtered rows per year — they are served by the sibling topics, not lost.
- **Complete grid, no suppression.** Every (year, geography,
  employee_type) cell in bronze carries all 27 labels, so after the family
  filter every cell carries exactly the 4 `Positions` labels and the pivot
  yields a complete wide grid with no NULL. No suppression markers exist in
  any year; zeros are real (`suppressed_to_null=False`). `fte_positions`
  and `avg_contract_days` are declared `nullable: False`; the two salary
  columns are NULL only on the §4b unit-error mask below, pinned by the
  `compensation_metrics_null_only_where_masked` quality check.
  `avg_annual_salary` of 0.0 is published at 5 small cells (2011-2013 and
  2023; none in 2024-25); the source does not say whether it means unpaid
  or unreported. Preserved.
- **Sub-$5,000 average salaries: a source unit error, MASKED per §4b
  (D-5, decided 2026-10-25).** 112 published cells (2012-2025; 118 with
  the 6 D-9 district copies) carry `avg_annual_salary` above 0 and below
  $5,000. 108 of them sit at 7 state/commission charter districts and are
  NULLed in `avg_annual_salary` and `avg_daily_salary` (fte_positions and
  avg_contract_days kept): `7820110` Odyssey Charter School every year
  2016-2025 (e.g. 2025 PK-12 teachers $543.26 on 34.47 FTE, daily $3.00),
  `7820120` Georgia Cyber Academy 2015, 2016 and 2018, `7830613`
  2017-2018, `7820119` 2014, `7820212` 2012, `7820616` 2017 and `7830619`
  2018-2019. 106 of the 108 are about 1/100 of the same school's pay in
  the nearest normal year at similar FTE and contract days (49x-142x the
  published figure; 100x it gives a plausible salary), e.g. `7820120`
  teachers $38,681.49 in 2016-17 (360 FTE), $395.69 in 2017-18 (387 FTE),
  $40,680.74 in 2018-19 (393 FTE). The other 2 are `7820119` support
  personnel 2014 ($3,575.38 on 6.5 FTE over 260 days, $13.75 a day; about
  1/12 of 2013), masked with the same school-year's two ~1/100 groups: no
  average salary is that low. Annual = daily x contract days still holds
  on all of them, which proves nothing: the daily figure is annual / days,
  so a mis-scaled annual yields a matching mis-scaled daily. The 4
  remaining cells are NOT ~1/100 but are masked too, under their own
  reason (decided 2026-10-27; cause unknown, not a plausible salary at a
  daily rate of $0.47-$21.05, §4b): `7820512` support personnel 2012
  ($2,194.20 on 1.0 FTE; school and district row), `605`/`6104` support
  personnel 2013 ($89.00 on 3.0 FTE) and `660`/`0307` PK-12 teachers 2023
  ($4,000.00 on 1.0 FTE). Both lists are explicit keys
  (`SALARY_UNIT_ERROR_CELLS`, `SALARY_IMPLAUSIBLE_CELLS`), never a bare
  `< 5000` rule, so a real low value is never masked by accident; the
  transform raises on any
  sub-$5,000 cell on neither list (a refresh must decide it) and on a
  listed key that no longer carries a sub-$5,000 value (stale list). The
  lists hold PUBLISHED cells only: the mask runs before the D-9 copy, so
  the 6 district rows copied from masked school rows (`7830619` 2018,
  `7820110` 2025) inherit the NULLs (114 unit-error cells in gold, 118
  masked cells with the 4 implausible ones).
- **Salary reconciliation: a rounding bound, not a fixed allowance
  (D-33).** All three figures are published to 2 decimal places (cents;
  hundredths of a day — verified: no value with more decimals in any of
  the 124,141 rows). If the unrounded averages reconcile exactly (annual =
  daily x days), rounding each published figure by at most 0.005 bounds
  the gap: |A - D x N| <= 0.005 x N + 0.005 x D + 0.005 + second-order
  terms (0.000075 with the true values replaced by the published ones), so
  the `annual_salary_reconciles_daily_times_days` check allows
  0.005 x (N + D) + 0.005075. Largest observed gap: 99.2% of the bound
  (2021 district 665 support personnel, $2.53 of $2.55); no row exceeds
  it. The old fixed $5 allowance had $0.02 of margin (max gap $4.98, 2018,
  699/0102 administrators on 33.33 days at $1,515.38 a day, whose bound
  is $7.75).
- **Observed ranges (all 15 bronze years):** contract days within [30, 260]
  (2024-25: [93, 260]; authored check allows [0, 366] — a contract cannot
  exceed a year); max salary 250,831.94 annual / 2,764.56 daily (2024-25:
  216,680.02 / 1,339.02; salaries get no upper cap — no
  physically-grounded bound exists).
- **District aggregate rows are passed through as published; a
  single-school charter's missing one is copied (D-9).** The source omits
  the district (`INSTN_NUMBER` = `ALL`) rows for some districts that have
  school rows: 30 of 233 in 2024-25 (29 single-school state charters, 7-digit
  782/783 codes, plus `799` State Schools), 6 in 2017-18, 2 in 2018-19 (all
  single-school charters), none in other years. Where a single-school
  charter does publish its district row it equals its school row exactly
  (every year; re-checked on every run by
  `single_school_charter_district_rows_equal_school_rows`), so
  `_charter_district_rows.add_single_school_charter_district_rows` copies
  the school rows to the district level for the 37 missing charter-years
  (manifest `derived`). `799` (several schools) still has no 2024-25
  district row; no other district row is built from school rows. The
  state-row check reads state rows only; the other checks are per row.
- **Employee groups present.** A row exists only for an employee group the
  entity reports positions in (no row has 0 FTE): 5,894 of the 40,860
  school-years and 72 of the 3,145 district-years lack at least one of the
  three groups; every state year has all three. The sibling topics share
  exactly these (year, geography, employee_type) cells.
- **Unit declarations (deviation from the restructure doc, forced by the
  toolchain):** the doc proposed `fte_positions` as `unit: ratio` +
  `metric_component: denominator` and `avg_contract_days` as `unit: ratio`.
  Neither survives contact with the emitter/validator: the contract emitter
  raises on a `metric_component` whose column is not `unit: count`
  (`contract_emitter._validate_metric_component`), and the percentage-scale
  check fails ANY `ratio` column whose median exceeds 1.5 (`ratio` means "a
  0-100 percentage divided by 100", which neither column is). Resolution:
  `fte_positions` is declared `unit: count` + `metric_component:
  "denominator"` — it IS a count (of positions, in FTE units, so
  legitimately fractional; `count` derives only the >= 0 range check, never
  integrality, so fractional values validate) and keeping the component tag
  preserves the machine-readable N behind the salary averages for
  MCP/Data Talk analysis dispatch. `avg_contract_days` takes the sanctioned
  §4a exemption (no `unit`; days are not a rescaled percentage) with its
  range enforced by the authored [0, 366] quality check instead.
- **Dedup is purely defensive.** The bronze natural key is verified unique
  in every file, files cover disjoint school years, and the pivot
  (`aggregate_function=None`) would itself raise on duplicate cells. The
  collision guard runs first; `sort_col="fte_positions"` would prefer a row
  with a reported count on any hypothetical future republication.
- **Averages never sum.** The three `avg_*` columns are entity-level means:
  a state average is not the sum (or mean) of district averages, and school
  averages must never be aggregated to rebuild district/state figures — use
  the published district/state rows. Documented in the contract limitations.
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.education.gosa._certified_personnel_shared import (
    BRONZE_DIR,
    EMPLOYEE_TYPE_MAP,
    SOURCE_NAME,
    SOURCE_TAGS,
    SOURCE_URL,
    read_combined_bronze,
)
from src.etl.education.gosa._charter_district_rows import (
    add_single_school_charter_district_rows,
    charter_district_quality_check,
)
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_detail_level,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    EDUCATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# =============================================================================
# Configuration
# =============================================================================

TOPIC = "certified_personnel_compensation"
GOLD_DIR = Path("data/gold/education/certified_personnel_compensation")

# The bronze DATA_CATEGORY family this sibling owns (raw label — the shared
# reader passes the bronze labels through unmapped).
POSITIONS_CATEGORY = "Positions"

# Published average annual salaries above 0 and below this must each be on
# one of the two reviewed lists below; any other raises (module docstring).
LOW_SALARY_THRESHOLD = 5_000

_ALL_GROUPS: tuple[str, ...] = ("administrators", "pk_12_teachers", "support_personnel")

# §4b mask (D-5): published cells whose average salary is a source units
# error (about 1/100 of the school's real pay). (district_code, school_code;
# None = the charter's PUBLISHED district row) -> {year: employee types}.
# avg_annual_salary and avg_daily_salary are NULLed; FTE and contract days
# are kept. Each district is a single-school charter whose published
# district row equals its school row. District rows copied from a masked
# school row (D-9: 7830619 in 2018, 7820110 in 2025) are not listed: the
# mask runs before the copy, so they inherit the NULLs.
SALARY_UNIT_ERROR_CELLS: dict[tuple[str, str | None], dict[int, tuple[str, ...]]] = {
    # Odyssey Charter School, every year 2016-2025.
    ("7820110", "0110"): {year: _ALL_GROUPS for year in range(2016, 2026)},
    ("7820110", None): {year: _ALL_GROUPS for year in range(2016, 2025)},
    # Support personnel 2014 is about 1/12 of 2013 ($3,575.38 on 6.5 FTE
    # over 260 days, $13.75 a day), masked with the same school-year's two
    # ~1/100 groups.
    ("7820119", "0119"): {2014: _ALL_GROUPS},
    ("7820119", None): {2014: _ALL_GROUPS},
    # Georgia Cyber Academy; 2017 ($38,681.49 PK-12 teachers) is normal.
    ("7820120", "0120"): {2015: _ALL_GROUPS, 2016: _ALL_GROUPS, 2018: _ALL_GROUPS},
    ("7820120", None): {2015: _ALL_GROUPS, 2016: _ALL_GROUPS, 2018: _ALL_GROUPS},
    ("7820212", "0212"): {2012: _ALL_GROUPS},
    ("7820212", None): {2012: _ALL_GROUPS},
    ("7820616", "0616"): {2017: _ALL_GROUPS},
    ("7820616", None): {2017: _ALL_GROUPS},
    ("7830613", "0613"): {
        2017: ("administrators", "pk_12_teachers"),
        2018: _ALL_GROUPS,
    },
    ("7830613", None): {
        2017: ("administrators", "pk_12_teachers"),
        2018: _ALL_GROUPS,
    },
    ("7830619", "0619"): {2018: _ALL_GROUPS, 2019: ("administrators",)},
    ("7830619", None): {2019: ("administrators",)},
}

# §4b mask (decided 2026-10-27): published sub-$5,000 cells that are not
# about 1/100 of a neighbouring year, so the units-error evidence does not
# apply, but are not a conceivable average salary (daily rates $0.47-$21.05).
# Masked like the unit-error cells under their own reason (cause unknown).
SALARY_IMPLAUSIBLE_CELLS: dict[tuple[str, str | None], dict[int, tuple[str, ...]]] = {
    # $89.00 on 3.0 FTE (2015: $16,908.92 on 4.0).
    ("605", "6104"): {2013: ("support_personnel",)},
    # $4,000.00 on 1.0 FTE (2022: $43,057.00 on 2.0).
    ("660", "0307"): {2023: ("pk_12_teachers",)},
    # $2,194.20 on 1.0 FTE (2013: $65,000.00 on 1.0).
    ("7820512", "0512"): {2012: ("support_personnel",)},
    ("7820512", None): {2012: ("support_personnel",)},
}

# Bronze DATA_SUB_CATEGORY label -> gold metric column. Applied (and recorded
# on the manifest with the "99999999" unmapped sentinel) BEFORE the pivot so
# a new bronze label fails manifest.write() instead of minting a stray gold
# column.
MEASURE_COLUMN_MAP: dict[str, str] = {
    "Number": "fte_positions",
    "Average Annual Salary": "avg_annual_salary",
    "Average Daily Salary": "avg_daily_salary",
    "Average Contract Days": "avg_contract_days",
}

# Gold fact column order. `detail_level` is carried through dedup /
# geography-nulling / export splitting, then dropped by export_to_parquet().
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "employee_type",
    "fte_positions",
    "avg_annual_salary",
    "avg_daily_salary",
    "avg_contract_days",
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "employee_type": pl.Utf8,
    "fte_positions": pl.Float64,
    "avg_annual_salary": pl.Float64,
    "avg_daily_salary": pl.Float64,
    "avg_contract_days": pl.Float64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS: list[str] = [
    "fte_positions",
    "avg_annual_salary",
    "avg_daily_salary",
    "avg_contract_days",
]

NATURAL_KEYS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "employee_type",
    "detail_level",
]

# The two salary columns the unit-error mask NULLs.
MASKED_SALARY_COLUMNS: list[str] = ["avg_annual_salary", "avg_daily_salary"]


# =============================================================================
# §4b unit-error mask (D-5)
# =============================================================================

_CELL_KEYS: list[str] = ["year", "district_code", "school_code", "employee_type"]


def _cell_frame(
    cells: dict[tuple[str, str | None], dict[int, tuple[str, ...]]],
) -> pl.DataFrame:
    """Flatten a reviewed-cell spec into one row per cell key."""
    rows = [
        (year, district_code, school_code, employee_type)
        for (district_code, school_code), years in cells.items()
        for year, employee_types in years.items()
        for employee_type in employee_types
    ]
    return pl.DataFrame(
        rows,
        schema={
            "year": pl.Int32,
            "district_code": pl.Utf8,
            "school_code": pl.Utf8,
            "employee_type": pl.Utf8,
        },
        orient="row",
    )


def _mask_salary_unit_errors(
    wide: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """NULL the two salary columns on the listed sub-$5,000 cells (§4b).

    Runs on PUBLISHED rows, before the D-9 district copy, so a copy of a
    masked school row inherits the NULLs. Raises when a published cell has
    0 < avg_annual_salary < LOW_SALARY_THRESHOLD and is on neither
    list (a refresh brought a new one: decide it, then list it), or when a
    listed cell no longer carries such a value (bronze changed: re-review).
    """
    unit_error = _cell_frame(SALARY_UNIT_ERROR_CELLS)
    implausible = _cell_frame(SALARY_IMPLAUSIBLE_CELLS)
    listed = pl.concat([unit_error, implausible])
    if listed.unique().height != listed.height:
        raise ValueError(f"{TOPIC}: a sub-$5,000 cell is listed twice")

    low = wide.filter(
        (pl.col("avg_annual_salary") > 0)
        & (pl.col("avg_annual_salary") < LOW_SALARY_THRESHOLD)
    ).select(_CELL_KEYS)
    unlisted = low.join(listed, on=_CELL_KEYS, how="anti", nulls_equal=True)
    if unlisted.height:
        raise ValueError(
            f"{TOPIC}: {unlisted.height} published cell(s) with 0 < "
            f"avg_annual_salary < {LOW_SALARY_THRESHOLD} are on neither "
            "SALARY_UNIT_ERROR_CELLS nor SALARY_IMPLAUSIBLE_CELLS — review "
            "each (about 1/100 of the school's pay in neighbouring years = "
            "unit error; otherwise decide whether it is a conceivable "
            f"salary) and list it: {unlisted.sort(_CELL_KEYS).rows()}"
        )
    stale = listed.join(low, on=_CELL_KEYS, how="anti", nulls_equal=True)
    if stale.height:
        raise ValueError(
            f"{TOPIC}: {stale.height} listed sub-$5,000 cell(s) no longer "
            "carry a published value under $5,000 — bronze changed; "
            f"re-review the lists: {stale.sort(_CELL_KEYS).rows()}"
        )

    flagged = wide.join(
        listed.with_columns(pl.lit(True).alias("_masked")),
        on=_CELL_KEYS,
        how="left",
        nulls_equal=True,
        maintain_order="left",
    )
    is_masked = pl.col("_masked").fill_null(False)
    reasons = (
        (
            unit_error,
            "D-5 source unit error: published average salary about 1/100 "
            "of the school's pay in neighbouring years at 7 single-school "
            "state charters (explicit SALARY_UNIT_ERROR_CELLS list of "
            "published cells; fte_positions and avg_contract_days kept). "
            "District rows later copied from a masked school row (D-9, "
            "manifest `derived`) inherit the NULL.",
        ),
        (
            implausible,
            "Implausible published average salary, cause unknown: under "
            "$5,000 (daily rate $0.47-$21.05) but not about 1/100 of a "
            "neighbouring year (explicit SALARY_IMPLAUSIBLE_CELLS list; "
            "fte_positions and avg_contract_days kept).",
        ),
    )
    for cells, reason in reasons:
        for col in MASKED_SALARY_COLUMNS:
            manifest.record_masked(
                column=col,
                count=cells.height,
                reason=reason,
                years=sorted(set(cells["year"].to_list())),
            )
    return flagged.with_columns(
        pl.when(is_masked).then(None).otherwise(pl.col(col)).alias(col)
        for col in MASKED_SALARY_COLUMNS
    ).drop("_masked")


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for this topic."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Read all 15 bronze files through the shared reader (read-loss,
    # per-file metadata, bronze counts, and the employee_type categorical are
    # recorded on this manifest inside the call).
    combined = read_combined_bronze(manifest)

    # 2. Filter to this sibling's measure family. The dropped rows belong to
    # the composition / experience siblings — record them per year so the
    # bronze-vs-gold row accounting stays honest.
    positions = combined.filter(pl.col("DATA_CATEGORY") == POSITIONS_CATEGORY)
    if positions.height == 0:
        raise ValueError(
            f"No '{POSITIONS_CATEGORY}' rows found in bronze under {BRONZE_DIR}"
        )
    logger.info(
        "Family filter kept %d '%s' rows; removed %d rows of sibling families %s",
        positions.height,
        POSITIONS_CATEGORY,
        combined.height - positions.height,
        sorted(set(combined["DATA_CATEGORY"].unique()) - {POSITIONS_CATEGORY}),
    )
    pre_filter = dict(combined.group_by("year").len().iter_rows())
    post_filter = dict(positions.group_by("year").len().iter_rows())
    for year in sorted(pre_filter):
        removed = pre_filter[year] - post_filter.get(year, 0)
        if removed > 0:
            manifest.record_filtered(
                year, removed, "sibling_family_rows_served_by_other_split_topics"
            )

    # 3. Map the four Positions labels to gold column names and record the
    # map BEFORE pivoting — the "99999999" sentinel default makes any new
    # bronze label fail manifest.write()'s unmapped guard instead of
    # silently minting a stray pivot column.
    positions = positions.with_columns(
        pl.col("DATA_SUB_CATEGORY")
        .replace_strict(MEASURE_COLUMN_MAP, default="99999999")
        .alias("measure_column")
    )
    manifest.record_categorical(
        column="measure_column",
        map_dict=MEASURE_COLUMN_MAP,
        bronze_series=positions["DATA_SUB_CATEGORY"],
        gold_series=positions["measure_column"],
    )

    # 4. Pivot long -> wide: one row per (year, geography, employee_type)
    # with the four measures as columns. aggregate_function=None raises on
    # duplicate cells, so a bronze republication can never be silently
    # aggregated away here.
    wide = positions.pivot(
        on="measure_column",
        index=["year", "district_code", "school_code", "employee_type", "detail_level"],
        values="measure_value",
        aggregate_function=None,
    )
    wide = pl.concat(harmonize_columns([wide], STANDARD_COLUMNS, TARGET_TYPES))
    logger.info("Pivoted to %d wide rows", wide.height)

    # 4a. §4b mask (D-5): NULL the salaries of the listed unit-error cells
    # BEFORE the D-9 copy below, so a district row copied from a masked
    # school row inherits the NULLs (module docstring).
    wide = _mask_salary_unit_errors(wide, manifest)

    # 4b. Single-school charters whose district row the source omits
    # (2018, 2019, 2025): copy the one school's rows to the district level
    # (D-9; module docstring). Before the collision guard so it sees them.
    wide = add_single_school_charter_district_rows(wide, manifest=manifest)

    # 5. Collision guard BEFORE dedup: duplicate natural keys with divergent
    # metrics would mean zfill merged two distinct entities or a file
    # republished a key — raise so it gets investigated, never let dedup
    # pick a silent winner.
    assert_no_natural_key_collisions(
        wide,
        natural_keys=NATURAL_KEYS,
        metric_cols=METRIC_COLUMNS,
        label=TOPIC,
    )
    # Tie-break: bronze keys are verified unique within every file and the
    # 15 files cover disjoint school years, so dedup is purely defensive.
    # sort_col="fte_positions" prefers a row with a reported position count
    # on any hypothetical future republication.
    pre_dedup = dict(wide.group_by("year").len().iter_rows())
    wide = deduplicate_by_detail_level(
        wide,
        school_keys=["year", "district_code", "school_code", "employee_type"],
        district_keys=["year", "district_code", "employee_type"],
        state_keys=["year", "employee_type"],
        sort_col="fte_positions",
    )
    post_dedup = dict(wide.group_by("year").len().iter_rows())
    for year in sorted(pre_dedup):
        removed = pre_dedup[year] - post_dedup.get(year, 0)
        if removed > 0:
            manifest.record_filtered(year, removed, "duplicate_rows_deduped")

    # 6. Geography nulling — the shared reader's sentinel translation already
    # left state rows (NULL, NULL) and district rows school_code=NULL, but
    # the shared rule source keeps transform and validator in lockstep. The
    # only §4b mask is the D-5 unit-error mask (step 4a).
    wide = null_aggregate_geography(
        wide,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    # Pre-export sanity. The complete bronze grid means every metric has
    # zero NULLs outside the masked salary cells (a few per year), so any
    # spike is a regression.
    spikes = check_null_rate_spikes(wide, METRIC_COLUMNS)
    if spikes.status == "warning":
        logger.warning("Unexpected NULL-rate spikes: %s", spikes.details)
    validate_output(wide, required_non_null=["year", "detail_level", "employee_type"])

    # 7. Manifest stats on the FINAL DataFrame, then export.
    manifest.record_gold_from_dataframe(wide)
    manifest.compute_metric_stats(wide, METRIC_COLUMNS)
    export_to_parquet(wide, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)

    # 8. Contract from the in-code column declaration.
    _emit_contract(year_range=(int(wide["year"].min()), int(wide["year"].max())))

    summary = manifest.tracker.summary()
    logger.info(
        "Done. Bronze rows: %s; gold rows: %s; years: %s",
        f"{summary['total_bronze']:,}",
        f"{summary['total_gold']:,}",
        summary["years_processed"],
    )

    # 9. ALWAYS LAST: validate the gold just written against the contract
    # just emitted. Raises GoldValidationError -> non-zero exit.
    run_topic_validation(GOLD_DIR)


def _quality_checks() -> list[dict]:
    """Cross-column / structural invariants (§15b), verified against bronze.

    Every check below was tested against all 15 bronze files (the 15th,
    2024-25, re-tested on 2026-10-24); observed margins are in the
    descriptions. None assumes every district with school rows has
    district rows.
    """
    implausible_cells = ", ".join(
        f"({year}, '{district_code}', '{school_code or ''}', '{employee_type}')"
        for year, district_code, school_code, employee_type in _cell_frame(
            SALARY_IMPLAUSIBLE_CELLS
        )
        .sort(_CELL_KEYS, nulls_last=True)
        .iter_rows()
    )
    return [
        {
            "name": "avg_contract_days_within_range",
            "description": (
                "Average contract days lies within [0, 366] — a contract "
                "cannot exceed a year. Authored because avg_contract_days "
                "declares no unit (days are not a rescaled percentage, so "
                "no range check auto-derives). Observed bronze range across "
                "all 15 years: [30, 260]."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} "
                "WHERE avg_contract_days IS NOT NULL "
                "AND (avg_contract_days < 0 OR avg_contract_days > 366)"
            ),
            "mustBe": 0,
        },
        {
            "name": "annual_salary_reconciles_daily_times_days",
            "description": (
                "The three compensation figures describe the same positions: "
                "avg_annual_salary equals avg_daily_salary x "
                "avg_contract_days up to the rounding of the published "
                "figures. Each is published to 2 decimal places, so if the "
                "unrounded averages reconcile exactly the gap is at most "
                "0.005 x (avg_contract_days + avg_daily_salary) + 0.005075 "
                "dollars (half a cent of the daily rate on every contract "
                "day, half a hundredth of a day at the daily rate, half a "
                "cent on the annual figure, plus second-order terms); the "
                "check counts rows over that bound. Rows with a masked "
                "(NULL) salary are skipped. Verified across all 124,141 "
                "rows, 2011-2025: none over; the largest gap is 99.2% of "
                "its bound (2021 district 665 support personnel, $2.53 of "
                "$2.55), and the largest in dollars $4.98 (2018 school "
                "699/0102 administrators, bound $7.75)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} "
                "WHERE avg_annual_salary IS NOT NULL "
                "AND avg_daily_salary IS NOT NULL "
                "AND avg_contract_days IS NOT NULL "
                "AND ABS(avg_annual_salary "
                "- (avg_daily_salary * avg_contract_days)) > "
                "0.005 * (avg_contract_days + ABS(avg_daily_salary)) + 0.005075"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_rows_exactly_3_per_year",
            "description": (
                "Structural fact: every year carries exactly 3 state-level "
                "rows — one per employee group (administrators, PK-12 "
                "teachers, support personnel). Verified in all 15 bronze "
                "years."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM ("
                "SELECT year FROM {object} GROUP BY year "
                "HAVING SUM(CASE WHEN district_code IS NULL "
                "THEN 1 ELSE 0 END) <> 3"
                ") AS bad"
            ),
            "mustBe": 0,
        },
        {
            "name": "compensation_metrics_null_only_where_masked",
            "description": (
                "The source publishes the complete Positions grid for every "
                "(year, geography, employee_type) cell (nothing is "
                "suppressed and zeros are real), so fte_positions and "
                "avg_contract_days are never NULL, and avg_annual_salary "
                "and avg_daily_salary are NULL together and only on the "
                "masked cells: the unit-error cells, all at 7-digit state "
                "or commission charter districts (codes starting 782 or "
                "783), and the 4 listed implausible cells. Counts rows "
                "breaking any of these."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} "
                "WHERE fte_positions IS NULL "
                "OR avg_contract_days IS NULL "
                "OR ((avg_annual_salary IS NULL) <> (avg_daily_salary IS NULL)) "
                "OR (avg_annual_salary IS NULL AND NOT ("
                "(LENGTH(district_code) = 7 "
                "AND SUBSTR(district_code, 1, 3) IN ('782', '783')) "
                "OR (year, district_code, COALESCE(school_code, ''), "
                f"employee_type) IN ({implausible_cells})))"
            ),
            "mustBe": 0,
        },
        {
            "name": "no_sub_5000_salaries_served",
            "description": (
                "No served avg_annual_salary is above 0 and below $5,000: "
                "every such published cell is NULL (the unit-error cells "
                "and the 4 implausible cells). Counts any row with such a "
                "salary, so a lost mask or an unreviewed new low value "
                "fails."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} "
                "WHERE avg_annual_salary > 0 AND avg_annual_salary < 5000"
            ),
            "mustBe": 0,
        },
        charter_district_quality_check(
            keys=["employee_type"],
            metrics=METRIC_COLUMNS,
            float_metrics=METRIC_COLUMNS,
            description=(
                "A single-school state charter (7-digit district code "
                "starting 782 or 783 whose rows carry one school code that "
                "year) has a district row for every school row, on the same "
                "employee_type, with the same fte_positions, "
                "avg_annual_salary, avg_daily_salary and avg_contract_days "
                "(to 1e-9 times the larger of 1 and the value), and no other "
                "district row; checked in every year 2011-2025. It covers "
                "the district rows the "
                "source publishes (the evidence that copying is exact) and "
                "the ones copied from the school row where the source omits "
                "them (2018, 2019, 2025)."
            ),
        ),
    ]


def _emit_contract(year_range: tuple[int, int]) -> None:
    """Emit the ODCS contract. Column order == STANDARD_COLUMNS minus
    detail_level."""
    write_data_dictionary(
        # 1.1.0: avg_annual_salary and avg_daily_salary are no longer
        # required (the D-5 unit-error mask NULLs 114 cells); no column,
        # type or grain change.
        version="1.1.0",
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Governor's Office of Education and Workforce Strategy (GOEWS, "
            "formerly GOSA) certified-personnel "
            "compensation dataset, compiled from local school systems' "
            "Certified/Classified Personnel Information (CPI) submissions. "
            "For every Georgia public school, for each school district "
            "(all but `799` State Schools in 2024-25; see limitations), and "
            "for the state as a whole, publishes four "
            "position measures per employee group "
            "(Administrators, PK-12 Teachers, Support Personnel): the "
            "full-time-equivalent (FTE) count of certified positions and the "
            "average annual salary, average daily salary, and average "
            "contract days of those positions. A school or district has a "
            "row only for the employee groups it reports positions in. "
            "Coverage runs from the "
            "2010-11 school year through 2024-25. This is one of three "
            "topics split from the retired certified_personnel dataset, all "
            "reading the same GOSA source: staff headcounts by certificate "
            "level, certification status, gender, employment status, and "
            "race/ethnicity live in certified_personnel_composition, and "
            "years-of-experience band headcounts live in "
            "certified_personnel_experience."
        ),
        title="Certified Personnel Compensation (Salaries and Positions)",
        summary=(
            "Average salaries, contract days, and FTE position counts for "
            "Georgia school staff by school, district, and state, 2011-2025."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "Ending calendar year of the school year. Year 2024 = "
                    "2023-2024 school year. Derived from the bronze "
                    "`LONG_SCHOOL_YEAR` column's ending year."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "nullable": True,
                "example": "644",
                "description": (
                    "GOSA district code (FK to the education districts "
                    "dimension): 3-digit zero-padded for standard districts, "
                    "7-digit for state/commission charter schools (present "
                    "from 2012 onward). NULL for state-level aggregate rows "
                    "(the bronze sentinel `ALL`)."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "nullable": True,
                "example": "0189",
                "description": (
                    "4-digit zero-padded GOSA school code (FK to the "
                    "education schools dimension, composite key with "
                    "district_code). NULL for district-level and "
                    "state-level aggregate rows (the bronze sentinel `ALL`)."
                ),
            },
            {
                "name": "employee_type",
                "type": "string",
                "nullable": False,
                "example": "pk_12_teachers",
                "validValues": sorted(EMPLOYEE_TYPE_MAP.values()),
                "short_description": (
                    "Which staff group the row covers: administrators, "
                    "PK-12 teachers, or support personnel."
                ),
                "description": (
                    "Certified employee group this row's position and "
                    "compensation figures cover. Snake_case recode of bronze "
                    "EMPLOYEE_TYPE: `administrators`, `pk_12_teachers`, "
                    "`support_personnel`."
                ),
            },
            {
                "name": "fte_positions",
                "type": "float64",
                "nullable": False,
                "unit": "count",
                "metric_component": "denominator",
                "example": 52.5,
                "short_description": (
                    "Full-time-equivalent count of certified positions in "
                    "this staff group — fractional because part-time "
                    "positions count as fractions."
                ),
                "description": (
                    "Full-time-equivalent (FTE) count of certified positions "
                    "for this employee group (bronze Positions/Number). An "
                    "FTE-style count, so legitimately fractional — part-time "
                    "positions contribute fractions of a position. This is "
                    "the N behind the three salary/contract-day averages "
                    "(their denominator). Do not sum school rows to rebuild "
                    "district or state totals — use the published aggregate "
                    "rows."
                ),
            },
            {
                "name": "avg_annual_salary",
                "type": "float64",
                "unit": "currency",
                "key_metric": True,
                "example": 62108.55,
                "null_meaning": (
                    "Masked, not suppressed: the source published an average "
                    "about 1/100 of the school's real pay (a units error) at "
                    "114 cells of 7 state/commission charter schools, "
                    "2012-2025, school rows and their district rows; and "
                    "at 4 cells under $5,000 that are not a plausible "
                    "average salary (cause unknown; see limitations). "
                    "fte_positions and avg_contract_days are still served "
                    "for those cells. No other cell is NULL."
                ),
                "short_description": (
                    "Average annual salary (US dollars) of this staff "
                    "group's certified positions."
                ),
                "description": (
                    "Average annual salary in US dollars across this "
                    "entity's certified positions in the employee group "
                    "(bronze Positions/Average Annual Salary). An "
                    "entity-level mean: never sum across entities, and a "
                    "state average is not the sum (or mean) of district "
                    "averages. Equals avg_daily_salary x avg_contract_days "
                    "up to the rounding of the three published figures "
                    "(enforced by a quality check). 5 cells publish 0.0; "
                    "the source does not say whether this means unpaid or "
                    "unreported. NULL on 114 cells (2012-2025) at 7 "
                    "state/commission charter districts (7820110 Odyssey "
                    "Charter School every year 2016-2025; 7820120 Georgia "
                    "Cyber Academy 2015, 2016 and 2018; 7820119 2014; "
                    "7820212 2012; 7820616 2017; 7830613 2017-2018; 7830619 "
                    "2018-2019), where the source published about 1/100 of "
                    "the same school's pay in other years at similar FTE "
                    "and contract days (e.g. 7820120 PK-12 teachers "
                    "$38,681.49 in 2016-17, $395.69 in 2017-18, $40,680.74 "
                    "in 2018-19 on 360-393 FTE): a units error, not pay. "
                    "Also NULL on 4 other cells under $5,000 that are not "
                    "plausible average salaries (see limitations). "
                    "Observed max: 250,831.94."
                ),
            },
            {
                "name": "avg_daily_salary",
                "type": "float64",
                "unit": "currency",
                "example": 328.62,
                "null_meaning": (
                    "Masked with avg_annual_salary on the same 118 cells "
                    "(114 unit errors, 4 implausible; the daily figure is "
                    "the annual one divided by contract days, so it carries "
                    "the same error). No other cell is NULL."
                ),
                "short_description": (
                    "Average daily salary (US dollars) of this staff "
                    "group's certified positions."
                ),
                "description": (
                    "Average daily salary in US dollars across this entity's "
                    "certified positions in the employee group (bronze "
                    "Positions/Average Daily Salary). An entity-level mean: "
                    "never sum across entities. Multiplied by "
                    "avg_contract_days it reproduces avg_annual_salary up "
                    "to the rounding of the published figures (observed "
                    "max: 2,764.56). NULL wherever avg_annual_salary is "
                    "masked (118 cells; see avg_annual_salary)."
                ),
            },
            {
                "name": "avg_contract_days",
                "type": "float64",
                "nullable": False,
                "example": 190.0,
                "short_description": (
                    "Average number of contract days per year for this "
                    "staff group's certified positions."
                ),
                "description": (
                    "Average number of contract days per year across this "
                    "entity's certified positions in the employee group "
                    "(bronze Positions/Average Contract Days). An "
                    "entity-level mean: never sum across entities. Declares "
                    "no `unit` (days are neither a rescaled percentage nor "
                    "a currency); the [0, 366] range is enforced by an "
                    "authored quality check instead (observed bronze range: "
                    "[30, 260])."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        suppressed_to_null=False,
        limitations=(
            "This source has no suppression markers in any year (2010-11 "
            "through 2024-25): every value is published and no zero is a "
            "suppressed cell. fte_positions and avg_contract_days are "
            "non-null on every row; avg_annual_salary and avg_daily_salary "
            "are NULL only on the 118 masked cells below. "
            "avg_annual_salary, avg_daily_salary, and avg_contract_days are "
            "entity-level means — never sum them across entities, and a "
            "state average is not the sum (or mean) of district averages; "
            "use the published district/state rows for aggregate analysis. "
            "avg_annual_salary is 0.0 at 5 small cells; the source does not "
            "say whether this means unpaid or unreported. At 7 "
            "state/commission charter districts (7820110 Odyssey Charter "
            "School every year 2016-2025, 7820120, 7820119, 7820212, "
            "7820616, 7830613, 7830619) the source published average "
            "salaries about 1/100 of the same school's pay in other years, "
            "a units error: those 114 cells (2012-2025, school rows and "
            "their district rows) are NULL in avg_annual_salary and "
            "avg_daily_salary, with fte_positions and avg_contract_days "
            "kept. Four other cells under $5,000 are NULL too: none is "
            "about 1/100 of a neighbouring year, but none is a plausible "
            "average salary (daily rates $0.47-$21.05) and the source gives "
            "no reason: 7820512 support personnel "
            "in 2012 ($2,194.20 on 1 FTE; school and district rows), "
            "district 605 school 6104 support personnel in 2013 ($89.00 on "
            "3 FTE) and district 660 school 0307 PK-12 teachers in 2023 "
            "($4,000.00 on 1 FTE). A school or district has a row "
            "only for the employee groups it reports positions in (about "
            "one school-year in seven lacks at least one group). "
            "fte_positions is "
            "an FTE-style fractional position count (part-time positions "
            "count as fractions), and it is the N behind the three "
            "averages; do not sum school rows to rebuild district or state "
            "position totals. District rows are served where the source "
            "publishes them. For a single-school state charter (7-digit "
            "district code) whose district row the source omits, the "
            "district row is a copy of its one school row (6 charters in "
            "2017-18, 2 in 2018-19, 29 in 2024-25); where the source does "
            "publish such a charter's district row, it equals the school "
            "row. `799` State Schools has school rows but no district row "
            "in 2024-25; its schools and the state rows are still served, "
            "and no other district row is built from school rows. State "
            "rows have NULL district_code and "
            "school_code; district rows have NULL school_code."
        ),
        quality_checks=_quality_checks(),
        tags=SOURCE_TAGS,
        non_additive=[
            {
                "column": "school_code",
                "metrics": ["fte_positions"],
                "reason": (
                    "Some positions are carried only on the district row, with no "
                    "school row, so school rows can add up to less than the published "
                    "district or state figure."
                ),
            }
        ],
        search_aliases={
            "en": [
                "teacher pay",
                "teacher salaries",
                "average salary",
                "administrator salaries",
                "support staff pay",
                "contract days",
                "FTE positions",
                "how much teachers earn",
            ],
            "es": [
                "salarios de maestros",
                "sueldo de docentes",
                "pago a maestros",
                "salario promedio",
                "salarios de administradores",
                "días de contrato",
                "personal de apoyo",
                "cuánto ganan los maestros",
            ],
        },
    )


if __name__ == "__main__":
    main()

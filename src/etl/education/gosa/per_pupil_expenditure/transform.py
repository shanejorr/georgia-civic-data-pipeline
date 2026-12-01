"""Transform shared FESR bronze into the per_pupil_expenditure gold topic.

The ANNUAL SPENDING PANEL half of the education §2a split of the former
merged ``financial_efficiency_star_rating`` topic (see
``src/etl/education/gosa/_fesr_shared.py``, which owns all bronze
reading/merging and documents the split and the manifest pass-through
scoping). This topic keeps every fiscal-year row of the panel — district
rows FY2014-FY2025 (180 traditional systems), school rows FY2017-FY2025 —
with the expenditure, enrollment, and per-pupil columns. The sibling topic
``financial_efficiency_star_rating`` (v2) keeps only the report-year rating
rows built FROM this panel (district FY2016-FY2019 + FY2024-FY2025, school
FY2017-FY2019 + FY2024-FY2025).

FY2025 refresh (2026-10-24): the FY2025 workbooks (school year 2024-25) are
read by the shared module's new district and school ``era_2025``; this
transform changed only its contract prose and quality-check descriptions
(re-measured through FY2025). Their FY2023/FY2024 back-window blocks
republish the held values exactly and the shared merges keep the 2023/2024
files' values, so every FY2014-FY2024 gold file is byte-identical to the
pre-refresh build. No column, enum value or grain changed, so the contract
stays 1.0.0. The 2025 district workbook's new ``District_Excluded_Amt_{yy}``
(FY2023-FY2025) is NOT carried: it is not the district total of the school
``excluded_expenditures`` (summed school excluded amounts cover a median ~7%
of it), so it does not fit that school-only column; the shared reader
ledgers it as a dropped-column ``read_loss`` event pending an owner decision
(a new district-only column, a minor bump, or leave it unserved).

Columns NOT carried from the combined frame:

- ``fesr_star_rating`` / ``is_non_compliant`` and the district rolling-window
  metrics — the rating measure family, served by
  ``financial_efficiency_star_rating``.
- ``ccrpi_single_score`` — DROPPED ENTIRELY from both derived topics
  (accepted, signed-off data loss of the §2a restructure; the annual CCRPI
  Single Score belongs to neither family, and CCRPI scores are served by the
  dedicated ccrpi_* topics).

Rows whose only surviving fact was a rating-family value (4 FY2018 school
rows carrying only ``is_non_compliant=false``) are dropped here and recorded
on the manifest — they live in the rating topic.

No demographic column: the source publishes no race, gender, or economic
breakdowns in any era of either family. Fiscal-year overlaps are resolved
per family in the shared module before the union (district: column-wise
merge keeping the financial block atomic; school: the key-universe rule
below), and the two families share no (year, district_code, school_code)
keys, so the union never collides across levels.

School key-universe rule (2026-09 review, Fix 1): each fiscal year's school
rows are the keys that fiscal year's OWN FESR publication lists; later
rolling-window files only fill NULL cells on those keys, and school codes
carried only by a later file's back-window (GaDOE re-coded schools restated
under new codes) are dropped inside the shared merge and ledgered as
``school_code_restated_in_later_publication`` — 11 FY2017 + 5 FY2018 keys,
including the four FY2017/FY2018 per-pupil-only rows the 2019 file annotates
as "involved in a FY18 code change" (``631/0379``, ``662/0197``,
``669/0393``, ``691/0289``). The manifest ledgers the discarded bronze ROWS
under that reason (and the all-null reason), not the keys — a key carried by
both the 2018 and 2019 files' FY2017 back-windows counts twice — so every
year's ``filtered`` equals its ``filtered_explicit`` (2026-09 review, Fix 2).
See ``_fesr_shared._merge_school_overlaps``.
The ``school_fte_sum_within_5pct_of_district_fte`` quality check guards a
recurrence.
"""

import logging
from pathlib import Path

import polars as pl

from src.etl.education.gosa import SOURCE_TAGS
from src.etl.education.gosa import _fesr_shared as shared
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    TransformManifest,
    export_to_parquet,
    validate_output,
)
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


# =============================================================================
# Configuration
# =============================================================================

TOPIC = "per_pupil_expenditure"
GOLD_DIR = Path("data/gold/education/per_pupil_expenditure")

# Gold fact column order — the annual-panel subset of the combined frame.
# `detail_level` is carried for export splitting and dropped on export.
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    # --- shared headline financial block (both levels) ---
    "total_expenditures",
    "fte_enrollment",
    "per_pupil_expenditure",
    "federal_per_pupil_expenditure",
    "state_local_per_pupil_expenditure",
    # --- district-only: federal/SL split of total_expenditures ---
    "federal_expenditures",
    "state_local_expenditures",
    # --- school-only: pre-allocation included split + post-allocation total split ---
    "included_expenditures",
    "included_federal_expenditures",
    "included_state_local_expenditures",
    "excluded_expenditures",
    "total_federal_expenditures",
    "total_state_local_expenditures",
    "pct_of_district_enrollment",
    # carried through, dropped on export
    "detail_level",
]

# Numeric metric columns of THIS topic (manifest stats + NULL-spike checks).
METRIC_COLUMNS: list[str] = [
    "total_expenditures",
    "fte_enrollment",
    "per_pupil_expenditure",
    "federal_per_pupil_expenditure",
    "state_local_per_pupil_expenditure",
    "federal_expenditures",
    "state_local_expenditures",
    "included_expenditures",
    "included_federal_expenditures",
    "included_state_local_expenditures",
    "excluded_expenditures",
    "total_federal_expenditures",
    "total_state_local_expenditures",
    "pct_of_district_enrollment",
]


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the bronze-to-gold pipeline for the annual PPE panel topic."""
    manifest = TransformManifest(
        topic=TOPIC, bronze_dir=shared.BRONZE_DIR, gold_dir=GOLD_DIR
    )

    # 1. Shared bronze processing (both families, all eras) — records read
    # loss, files, bronze counts, §4b masks, and overlap merges on this
    # manifest (pass-through scoping; see the shared module docstring).
    combined = shared.build_combined_frame(manifest)

    # 2. Select the annual-panel measure family: every row, panel columns only
    # (rating-family columns + ccrpi_single_score stay behind — see module
    # docstring).
    panel = combined.select(STANDARD_COLUMNS)

    # 3. Drop rows with no expenditure-family fact (rows whose only surviving
    # value was a rating-family column). Verified shape: 4 FY2018 school rows
    # carrying only is_non_compliant=false.
    no_fact = ~pl.any_horizontal([pl.col(c).is_not_null() for c in METRIC_COLUMNS])
    null_rows = panel.filter(no_fact)
    if null_rows.height:
        for year, n in sorted(null_rows.group_by("year").len().iter_rows()):
            manifest.record_filtered(
                int(year),
                int(n),
                "no_expenditure_facts_row_kept_only_in_financial_efficiency_"
                "star_rating",
            )
        logger.info(
            "Dropped %d row(s) with no expenditure-family fact (kept in the "
            "rating topic): %s",
            null_rows.height,
            null_rows.select("year", "district_code", "school_code").to_dicts(),
        )
        panel = panel.filter(~no_fact)

    # 4. Pre-export sanity. Structural NULL patterns (level-specific columns
    # NULL on the other level; district FY2014 has no federal/SL breakdown)
    # are expected to trip the spike detector — logged for reviewer
    # cross-check.
    spike_result = check_null_rate_spikes(panel, METRIC_COLUMNS)
    if spike_result.status == "warning":
        logger.warning(
            "NULL-rate spikes (expected structural patterns — see module "
            "docstring): %s",
            spike_result.details,
        )
    validate_output(panel, required_non_null=["year", "detail_level", "district_code"])

    # 5. Manifest stats on the FINAL DataFrame, then export by detail level.
    manifest.record_gold_from_dataframe(panel)
    manifest.compute_metric_stats(panel, METRIC_COLUMNS)
    export_to_parquet(panel, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)

    # 6. Contract + README from the in-code column declaration.
    _emit_contract_and_readme(
        year_range=(int(panel["year"].min()), int(panel["year"].max()))
    )

    summary = manifest.tracker.summary()
    logger.info(
        "Done. Bronze rows: %s; gold rows: %s; years: %s",
        f"{summary['total_bronze']:,}",
        f"{summary['total_gold']:,}",
        summary["years_processed"],
    )

    # 7. ALWAYS LAST: validate the gold just written against the contract just
    # emitted. Raises GoldValidationError -> non-zero exit.
    run_topic_validation(GOLD_DIR)


def _emit_contract_and_readme(year_range: tuple[int, int]) -> None:
    """Emit the ODCS contract and gold README via ``write_data_dictionary``."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Annual per-pupil expenditure panel for Georgia public school "
            "districts and schools under the Financial Efficiency Star "
            "Rating (FESR) methodology of the Governor's Office of Education "
            "and Workforce Strategy (GOEWS, formerly GOSA): total, federal, "
            "and state/local "
            "expenditures, full-time-equivalent K-12 enrollment, and the "
            "resulting per-pupil expenditure (PPE) for every fiscal year the "
            "FESR downloads cover — district rows FY2014-FY2025 (the 180 "
            "traditional systems), school rows FY2017-FY2025 (all schools, "
            "including charter authorizers). District rows additionally carry "
            "the federal vs state/local split of total expenditures; school "
            "rows additionally carry the pre-allocation included/excluded "
            "expenditure split and the school's share of district enrollment. "
            "This is the FESR included-cost per-pupil series, whereas the "
            "k12_expenditures topic is the full function-level expenditure "
            "ledger — their totals intentionally differ (FESR excludes "
            "capital, debt, and other non-included costs). It is also the "
            "reliable school-level PPE series: the k12_expenditures school "
            "per-pupil column equals the total dollar amount on every "
            "2023-24 school row and on about 3,000 mostly non-traditional "
            "school rows a year in most other years. The FESR star "
            "ratings built from this panel live in the sibling "
            "financial_efficiency_star_rating topic."
        ),
        title="Per-Pupil Expenditure (FESR)",
        summary=(
            "Annual per-pupil spending — total, federal, and state/local — "
            "for Georgia school districts (2014-2025) and schools "
            "(2017-2025), from the FESR methodology."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "Fiscal year the row's expenditure and enrollment inputs "
                    "refer to (e.g. FY2024 = 2023-24 school year). Differs "
                    "from the bronze filename year for back-window rows: each "
                    "rolling FESR report covers up to 3 fiscal years, but "
                    "gold keys every row by the actual fiscal year."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "nullable": False,
                "example": "657",
                "description": (
                    "GOSA district/system code (FK to districts dimension), "
                    "zero-padded to 3 digits (7-digit codes are charter "
                    "authorizers, school rows only). District-detail rows "
                    "cover the 180 traditional school systems (codes "
                    "601-793); school-detail rows additionally include "
                    "charter authorizer codes. Populated on every row."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "example": "0103",
                "null_meaning": (
                    "Populated only on school-detail rows; NULL on every "
                    "district-detail row (the district level has no school "
                    "code). The geography-key NULL pattern is how detail "
                    "level is read from the unioned table."
                ),
                "description": (
                    "GOSA school code, zero-padded to 4 characters (composite "
                    "FK to schools dimension with district_code; not globally "
                    "unique on its own). Populated on school rows only — "
                    "district aggregate rows carry NULL."
                ),
            },
            {
                "name": "total_expenditures",
                "type": "float64",
                "unit": "currency",
                "example": 8125000.0,
                "description": (
                    "Total expenditures for the fiscal year (nominal dollars, "
                    "not inflation-adjusted). For DISTRICT rows this is the "
                    "district's total included expenditures (= "
                    "federal_expenditures + state_local_expenditures within "
                    "$1, enforced by a quality check). For SCHOOL rows this "
                    "is the per-school total — included expenditures plus the "
                    "school's allocated share of district central costs (= "
                    "total_federal_expenditures + total_state_local_"
                    "expenditures within $10; from FY22 also folds in "
                    "Allocated CCA and Alternative Program costs, so FY22+ "
                    "school totals are not strictly comparable to FY17-FY21). "
                    "per_pupil_expenditure = total_expenditures / "
                    "fte_enrollment at both levels."
                ),
            },
            {
                "name": "fte_enrollment",
                "type": "int64",
                "unit": "count",
                "metric_component": "denominator",
                "example": 984,
                "description": (
                    "Full-time-equivalent K-12 enrollment, the denominator of "
                    "per_pupil_expenditure (per_pupil_expenditure = "
                    "total_expenditures / fte_enrollment within rounding at "
                    "both detail levels, enforced by a quality check)."
                ),
            },
            {
                "name": "per_pupil_expenditure",
                "type": "float64",
                "unit": "currency",
                "key_metric": True,
                "label": "Per-Pupil Expenditure",
                "example": 9349.52,
                "short_description": (
                    "Total dollars spent per student for the fiscal year "
                    "(nominal, not inflation-adjusted)."
                ),
                "description": (
                    "Per-pupil expenditure for the fiscal year (nominal "
                    "dollars) = total_expenditures / fte_enrollment, as "
                    "published (rounded to cents by the source). A few "
                    "Fulton County (district 660) school rows in FY21/FY22 are "
                    "negative — faithful GOSA restatements preserved per §4b, "
                    "not errors. Very small schools publish extreme values: "
                    "18 school rows (9 schools, one to four a year in "
                    "FY2017-FY2025) have an fte_enrollment of 10 or fewer, "
                    "e.g. Dooly County Prep Academy (646/0205) at 1 FTE and "
                    "$243,148.59 per pupil in FY2025, and the topic's "
                    "maximum, Hank Aaron New Beginnings Academy (761/0403) at "
                    "9 FTE and about $544,470 in FY2022. Published as is; "
                    "filter on fte_enrollment before ranking or averaging "
                    "schools."
                ),
            },
            {
                "name": "federal_per_pupil_expenditure",
                "type": "float64",
                "unit": "currency",
                "example": 578.3,
                "null_meaning": (
                    "NULL for district FY2014 (the 2016 workbook, the only "
                    "source covering FY14, published no federal/state-local "
                    "breakdown)."
                ),
                "description": (
                    "Federal portion of per_pupil_expenditure (nominal "
                    "dollars). federal_per_pupil_expenditure + "
                    "state_local_per_pupil_expenditure = "
                    "per_pupil_expenditure within rounding (enforced by a "
                    "quality check). NULL for district FY2014."
                ),
            },
            {
                "name": "state_local_per_pupil_expenditure",
                "type": "float64",
                "unit": "currency",
                "example": 8771.22,
                "null_meaning": "NULL for district FY2014 (no breakdown published).",
                "description": (
                    "State + local portion of per_pupil_expenditure (nominal "
                    "dollars). NULL for district FY2014."
                ),
            },
            {
                "name": "federal_expenditures",
                "type": "float64",
                "unit": "currency",
                "example": 5542000.0,
                "null_meaning": (
                    "Populated on DISTRICT rows only (NULL on every school "
                    "row — schools instead publish "
                    "total_federal_expenditures, the same federal share of "
                    "total_expenditures, plus the distinct "
                    "included_federal_expenditures pre-allocation split). "
                    "Also NULL for district FY2014, whose only source "
                    "published totals without a breakdown."
                ),
                "description": (
                    "Federal portion of the district's total_expenditures "
                    "(nominal dollars). District-detail rows only. The "
                    "school-level analogue of this quantity is "
                    "total_federal_expenditures (both split the shared "
                    "total_expenditures column); they are kept as separate "
                    "columns because the school download names them "
                    "differently and additionally publishes the "
                    "pre-allocation included_* split, which districts do not."
                ),
            },
            {
                "name": "state_local_expenditures",
                "type": "float64",
                "unit": "currency",
                "example": 79501000.0,
                "null_meaning": (
                    "Populated on DISTRICT rows only (NULL on every school "
                    "row — schools publish total_state_local_expenditures "
                    "instead). Also NULL for district FY2014 (no breakdown)."
                ),
                "description": (
                    "State + local portion of the district's "
                    "total_expenditures (nominal dollars). District-detail "
                    "rows only; the school-level analogue is "
                    "total_state_local_expenditures."
                ),
            },
            {
                "name": "included_expenditures",
                "type": "float64",
                "unit": "currency",
                "example": 7413403.4,
                "null_meaning": (
                    "Populated on SCHOOL rows only (NULL on every district "
                    "row — the district download has no pre-allocation "
                    "included split; a district's total_expenditures IS its "
                    "included total)."
                ),
                "description": (
                    "Total included expenditures for the school (nominal "
                    "dollars), BEFORE allocation of district central costs — "
                    "the school's total_expenditures equals "
                    "included_expenditures plus its allocated central-cost "
                    "share. School-detail rows only. Placeholder $0 values on "
                    "unreported/non-compliant FY17-FY18 rows are NULLed per "
                    "§4b (see limitations)."
                ),
            },
            {
                "name": "included_federal_expenditures",
                "type": "float64",
                "unit": "currency",
                "example": 456789.0,
                "null_meaning": (
                    "Populated on SCHOOL rows only (NULL on district rows)."
                ),
                "description": (
                    "Federal portion of the school's included_expenditures "
                    "(nominal dollars). included_federal_expenditures + "
                    "included_state_local_expenditures = "
                    "included_expenditures (exact in the canonical bronze "
                    "blocks; enforced by a quality check). School-detail rows "
                    "only. FY17-FY18 placeholder $0 values NULLed per §4b. A "
                    "small number of rows (24 across nine districts, "
                    "FY2017-FY2025, none in FY2022 or FY2024) carry negative "
                    "values — federal-side restatements faithful to bronze, "
                    "preserved per §4b."
                ),
            },
            {
                "name": "included_state_local_expenditures",
                "type": "float64",
                "unit": "currency",
                "example": 6956614.4,
                "null_meaning": (
                    "Populated on SCHOOL rows only (NULL on district rows)."
                ),
                "description": (
                    "State + local portion of the school's "
                    "included_expenditures (nominal dollars). School-detail "
                    "rows only. FY17-FY18 placeholder $0 values NULLed per "
                    "§4b."
                ),
            },
            {
                "name": "excluded_expenditures",
                "type": "float64",
                "unit": "currency",
                "example": 120000.0,
                "null_meaning": (
                    "Populated on SCHOOL rows only (NULL on district rows)."
                ),
                "description": (
                    "Expenditures excluded from the PPE computation (nominal "
                    "dollars) per the FESR methodology. NOT a component of "
                    "total_expenditures (totals = included + allocated "
                    "central costs). School-detail rows only. A few rows per "
                    "year carry negative values (52 rows under 19 district "
                    "codes, charter systems included; one to ten in each of "
                    "FY2017-FY2025) — faithful GOSA "
                    "restatements preserved per §4b. FY17-FY18 placeholder $0 "
                    "values NULLed per §4b. No district-level counterpart is "
                    "served: the 2025 district workbook's district excluded "
                    "expenditures (FY2023-FY2025) are a different, much "
                    "larger quantity and are not carried (see limitations)."
                ),
            },
            {
                "name": "total_federal_expenditures",
                "type": "float64",
                "unit": "currency",
                "example": 500000.0,
                "null_meaning": (
                    "Populated on SCHOOL rows only (NULL on district rows — "
                    "the district analogue is federal_expenditures)."
                ),
                "description": (
                    "Federal portion of the school's total_expenditures "
                    "(post-allocation; nominal dollars). The school-level "
                    "analogue of the district's federal_expenditures (both "
                    "split the shared total_expenditures). School-detail rows "
                    "only. FY17-FY18 placeholder $0 values NULLed per §4b."
                ),
            },
            {
                "name": "total_state_local_expenditures",
                "type": "float64",
                "unit": "currency",
                "example": 7625000.0,
                "null_meaning": (
                    "Populated on SCHOOL rows only (NULL on district rows — "
                    "the district analogue is state_local_expenditures)."
                ),
                "description": (
                    "State + local portion of the school's total_expenditures "
                    "(post-allocation; nominal dollars). School-detail rows "
                    "only; the district analogue is state_local_expenditures. "
                    "FY17-FY18 placeholder $0 values NULLed per §4b."
                ),
            },
            {
                "name": "pct_of_district_enrollment",
                "type": "float64",
                "unit": "proportion",
                "example": 0.2912,
                "null_meaning": (
                    "Populated on SCHOOL rows only (NULL on district rows). "
                    "Also NULL on the charter-system (7-digit district_code) "
                    "school rows of FY2019-FY2024, whose files publish no "
                    "share for schools outside a traditional district's "
                    "rollup, and on one charter row each in FY2017 and "
                    "FY2018. The FY2017, FY2018 and FY2025 files publish 1.0 "
                    "for charter-system schools (each charter system is a "
                    "single school)."
                ),
                "description": (
                    "The school's share of its district's total enrollment, "
                    "0-1 decimal (0.2912 = 29.12%%), used by the FESR "
                    "methodology to allocate district central costs. "
                    "School-detail rows only. Caveat: within-district sums "
                    "are not a strict partition — beyond rounding they "
                    "exceed 1.005 in 59 district-years (12 districts, "
                    "FY2019-FY2025; none in FY2017-FY2018), up to 1.855 for "
                    "district 666 in FY2025 (district 666 sums to 1.66-1.86 "
                    "in every year FY2019-FY2025), faithful to bronze."
                ),
            },
        ],
        source=shared.SOURCE_NAME,
        source_url=shared.SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        suppressed_to_null=False,
        limitations=(
            "Two detail levels (district, school) in one fact table, split by "
            "parquet filename; school_code is NULL on district rows. Detail "
            "level is read from the geography-key NULL pattern. The district "
            "level covers FY2014-FY2025 (180 traditional systems, codes "
            "601-793, no charters/RESAs/state agencies); the school level "
            "covers FY2017-FY2025 (all schools, including charter "
            "authorizers). School rows for each fiscal year are the schools "
            "listed by that fiscal year's OWN FESR publication; later "
            "rolling-window files that republish the year only fill NULL "
            "cells on those schools, and school codes that appear only in a "
            "later file's back-window (GOSA re-coded schools restated under "
            "new codes — 11 FY2017 and 5 FY2018 keys, including the four "
            "FY2017/FY2018 per-pupil-only rows the 2019 file annotates as "
            "involved in a FY18 code change) are dropped and ledgered in "
            "_transform_manifest.json as "
            "school_code_restated_in_later_publication, so a district-year "
            "never carries two breakouts of the same money; a quality check "
            "keeps 3-digit-district school fte_enrollment sums within 5%% of "
            "the district row. Verified in gold: in every 3-digit "
            "district-year the school rows sum to the district row's "
            "fte_enrollment exactly, and to its total_expenditures within "
            "0.3%% in every district-year except two in FY2025 (district 705 "
            "+1.85%%, district 755 -0.88%%); the two levels come from "
            "independent GOSA downloads, so exact dollar agreement is not "
            "guaranteed. "
            "Level-specific columns are NULL on the other level: "
            "federal_expenditures / state_local_expenditures are "
            "district-only; included_* / excluded_expenditures / "
            "total_federal_expenditures / total_state_local_expenditures / "
            "pct_of_district_enrollment are school-only. The district "
            "federal_expenditures and the school total_federal_expenditures "
            "are the same federal share of total_expenditures but are kept "
            "as separate columns (different source naming; schools also "
            "publish the distinct pre-allocation included_* split). District "
            "federal/state-local breakdowns are NULL for FY2014 (the only "
            "source covering FY14 published totals only). The 2025 district "
            "workbook adds a district excluded-expenditure figure "
            "(District_Excluded_Amt_23/_24/_25, FY2023-FY2025) that is NOT "
            "carried: "
            "it is not the district total of the school "
            "excluded_expenditures (in FY2025 the district's schools' "
            "excluded amounts sum to a median ~7%% of it), so it does not "
            "fit that school-only column; the omission is ledgered in "
            "_transform_manifest.json read_loss. FY2022 methodology "
            "change: from FY22 school total_expenditures (and "
            "per_pupil_expenditure) additionally include Allocated CCA and "
            "Alternative Program costs (still so in FY2025, per that file's "
            "variable key), so FY22+ school totals are not "
            "strictly comparable to FY17-FY21. This is the FESR "
            "included-cost per-pupil series — totals intentionally differ "
            "from the k12_expenditures function-level expenditure ledger. "
            "Placeholder $0 school expenditure amounts on "
            "unreported/non-compliant FY17-FY18 rows are NULLed per §4b (see "
            "_transform_manifest.json masked_values). One FY2021 school row "
            "(7830629/0629) publishes the literal 'Non-Compliant' publisher "
            "status in all three per-pupil columns; those three values are "
            "NULL here (recorded in masked_values; the status is preserved as "
            "is_non_compliant in the financial_efficiency_star_rating topic). "
            "Negative dollar values "
            "occur in three places and are faithful GOSA restatements "
            "preserved as-is: per_pupil_expenditure / total_expenditures / "
            "included_expenditures and their state-local components on three "
            "district 660 (Fulton County) school rows in FY21-FY22; "
            "excluded_expenditures on a few rows every year (52 rows, "
            "FY2017-FY2025); and included_federal_expenditures on 24 rows "
            "across nine districts (FY2017-FY2025). "
            "Currency is nominal dollars (not inflation-adjusted). No "
            "cell-level small-cell suppression exists in this source; NULLs "
            "are structural or §4b masks, never suppression."
        ),
        tags=SOURCE_TAGS,
        quality_checks=_quality_checks(),
        search_aliases={
            "en": [
                "spending per student",
                "cost per student",
                "per student funding",
                "PPE",
                "dollars per pupil",
                "federal and local spending",
                "school spending",
                "money per student",
                "funding per child",
            ],
            "es": [
                "gasto por estudiante",
                "gasto por alumno",
                "costo por estudiante",
                "fondos por estudiante",
                "dólares por alumno",
                "inversión por estudiante",
                "gasto escolar",
                "dinero por estudiante",
            ],
        },
    )


def _quality_checks() -> list[dict]:
    """Cross-column invariants of the annual PPE panel (§15b).

    Level-specific checks discriminate detail by the geography-key NULL
    pattern (school ⟺ school_code IS NOT NULL; district ⟺ school_code IS
    NULL). Range checks (unit-derived) are emitted automatically and not
    duplicated here.
    """
    return [
        # --- shared per-pupil identity (both levels) ---
        {
            "name": "ppe_consistent_with_total_over_fte",
            "description": (
                "per_pupil_expenditure = total_expenditures / fte_enrollment "
                "within $0.05 wherever all three are published and enrollment "
                "is positive, at BOTH detail levels (source rounds PPE to "
                "cents; max observed deviation ~$0.021, an FY2022 school "
                "row; FY2025 max $0.005)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE per_pupil_expenditure IS "
                "NOT NULL AND total_expenditures IS NOT NULL AND "
                "fte_enrollment IS NOT NULL AND fte_enrollment > 0 AND "
                "ABS(per_pupil_expenditure - total_expenditures / "
                "fte_enrollment) > 0.05"
            ),
            "mustBe": 0,
        },
        {
            "name": "per_pupil_components_reconcile",
            "description": (
                "federal_per_pupil_expenditure + "
                "state_local_per_pupil_expenditure = per_pupil_expenditure "
                "within $0.20 wherever all three are published, at both "
                "detail levels (gold max gap $0.016, FY2022; FY2025 max "
                "$0.01; the $0.20 "
                "tolerance is headroom — before the school key-universe rule "
                "the loosest rows were two FY17 back-window restatements "
                "from the 2019 file at $0.170, now dropped)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE per_pupil_expenditure IS "
                "NOT NULL AND federal_per_pupil_expenditure IS NOT NULL AND "
                "state_local_per_pupil_expenditure IS NOT NULL AND "
                "ABS(per_pupil_expenditure - (federal_per_pupil_expenditure + "
                "state_local_per_pupil_expenditure)) > 0.20"
            ),
            "mustBe": 0,
        },
        # --- district-only: federal/SL split reconciles with total ---
        {
            "name": "district_expenditure_components_reconcile",
            "description": (
                "District rows (school_code IS NULL): federal_expenditures + "
                "state_local_expenditures = total_expenditures within $1 "
                "wherever the breakdown exists (exact to the cent in every "
                "gold-source block)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NULL AND "
                "total_expenditures IS NOT NULL AND federal_expenditures IS "
                "NOT NULL AND state_local_expenditures IS NOT NULL AND "
                "ABS(federal_expenditures + state_local_expenditures - "
                "total_expenditures) > 1.0"
            ),
            "mustBe": 0,
        },
        # --- school-only: included split + total split reconcile ---
        {
            "name": "school_included_components_reconcile",
            "description": (
                "School rows (school_code IS NOT NULL): "
                "included_federal_expenditures + "
                "included_state_local_expenditures = included_expenditures "
                "within $1 wherever all three are published (exact in the "
                "canonical bronze blocks; gold max gap $0.00)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NOT NULL "
                "AND included_expenditures IS NOT NULL AND "
                "included_federal_expenditures IS NOT NULL AND "
                "included_state_local_expenditures IS NOT NULL AND "
                "ABS(included_expenditures - (included_federal_expenditures + "
                "included_state_local_expenditures)) > 1.0"
            ),
            "mustBe": 0,
        },
        {
            "name": "school_total_components_reconcile",
            "description": (
                "School rows: total_federal_expenditures + "
                "total_state_local_expenditures = total_expenditures within "
                "$10 wherever all three are published (GOSA rounding noise; "
                "gold max gap $7.00, FY20; FY2025 max $0.01)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NOT NULL "
                "AND total_expenditures IS NOT NULL AND "
                "total_federal_expenditures IS NOT NULL AND "
                "total_state_local_expenditures IS NOT NULL AND "
                "ABS(total_expenditures - (total_federal_expenditures + "
                "total_state_local_expenditures)) > 10.0"
            ),
            "mustBe": 0,
        },
        # --- level-specific column population (the merge invariant) ---
        {
            "name": "school_only_columns_null_on_district_rows",
            "description": (
                "School-only columns (included_*, excluded_expenditures, "
                "total_federal/state_local_expenditures, "
                "pct_of_district_enrollment) must be NULL on every district "
                "row (school_code IS NULL) — they have no district analog."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NULL AND "
                "(included_expenditures IS NOT NULL OR "
                "included_federal_expenditures IS NOT NULL OR "
                "included_state_local_expenditures IS NOT NULL OR "
                "excluded_expenditures IS NOT NULL OR "
                "total_federal_expenditures IS NOT NULL OR "
                "total_state_local_expenditures IS NOT NULL OR "
                "pct_of_district_enrollment IS NOT NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "district_only_columns_null_on_school_rows",
            "description": (
                "District-only columns (federal_expenditures, "
                "state_local_expenditures) must be NULL on every school row "
                "(school_code IS NOT NULL)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NOT NULL "
                "AND (federal_expenditures IS NOT NULL OR "
                "state_local_expenditures IS NOT NULL)"
            ),
            "mustBe": 0,
        },
        # --- geography-key shape (both levels) ---
        {
            "name": "district_code_never_null",
            "description": (
                "Every row (district or school) carries a populated "
                "district_code — this topic has no state-rollup rows."
            ),
            "dimension": "completeness",
            "query": "SELECT COUNT(*) FROM {object} WHERE district_code IS NULL",
            "mustBe": 0,
        },
        {
            "name": "district_code_length_3_or_7",
            "description": (
                "district_code is a 3-char county/city code or a 7-char "
                "charter-authorizer code — any other length means the ID "
                "formatting regressed."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} "
                "WHERE LENGTH(district_code) NOT IN (3, 7)"
            ),
            "mustBe": 0,
        },
        {
            "name": "school_code_length_4_when_present",
            "description": (
                "Where populated (school rows), school_code is zero-padded to "
                "exactly 4 characters, matching the schools dimension key."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NOT NULL "
                "AND LENGTH(school_code) <> 4"
            ),
            "mustBe": 0,
        },
        # --- school key-universe rule (no restated breakout double count) ---
        {
            "name": "school_fte_sum_within_5pct_of_district_fte",
            "description": (
                "For every 3-digit district-year that has a district row, the "
                "school rows' SUM(fte_enrollment) does not exceed 1.05 x the "
                "district row's fte_enrollment. Guards the school key-universe "
                "rule: a re-coded school breakout restated by a later "
                "publication surviving next to the original one double-counts "
                "enrollment (Baldwin County 605 FY2017 reached 1.54 before the "
                "rule). Verified max ratio in gold (FY2017-FY2025): 1.00."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT s.year, s.district_code "
                "FROM {object} s JOIN {object} d ON d.year = s.year "
                "AND d.district_code = s.district_code AND d.school_code IS NULL "
                "WHERE s.school_code IS NOT NULL AND LENGTH(s.district_code) = 3 "
                "AND s.fte_enrollment IS NOT NULL AND d.fte_enrollment IS NOT "
                "NULL AND d.fte_enrollment > 0 "
                "GROUP BY s.year, s.district_code, d.fte_enrollment "
                "HAVING SUM(s.fte_enrollment) > 1.05 * d.fte_enrollment"
                ") AS over_limit"
            ),
            "mustBe": 0,
        },
        {
            "name": "district_universe_complete_per_year",
            "description": (
                "Every fiscal year carries exactly one district row for each "
                "of the 180 traditional districts (identical code universe in "
                "all 10 district bronze files, 2016-2025). A different count "
                "means rows "
                "were dropped or a new entity appeared."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year FROM {object} "
                "WHERE school_code IS NULL GROUP BY year "
                "HAVING COUNT(*) <> 180 OR COUNT(DISTINCT district_code) <> 180"
                ") AS bad_years"
            ),
            "mustBe": 0,
        },
    ]


if __name__ == "__main__":
    main()

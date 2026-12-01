"""Transform the shared Pathways bronze into pathway_completion_world_language gold.

One of FOUR sibling single-metric topics created by the education §2a
restructure (2026-07) of the retired `pathway_graduation_rate` topic, whose
single table mixed four measure families (four independent per-area
rates). Each rate is the four-year adjusted cohort graduation rate of the
students who completed that area's pathway — GaDOE's published "Pathways
Graduation Rate". The bronze directory keeps the retired topic's name
(`data/bronze/education/georgiainsights/pathway_graduation_rate/` — the
`enrollment_by_subgroup_programs` shared-bronze precedent). The siblings:

    * pathway_completion_advanced_academic — advanced_academic_pathway_rate
    * pathway_completion_ctae              — ctae_pathway_rate
    * pathway_completion_fine_arts         — fine_arts_pathway_rate
    * pathway_completion_world_language    — world_language_pathway_rate  <- THIS

Semantics (corrected 2026-09, data review Fix 1). The 2026-07 split
described the metric as the share of each graduating cohort completing a
pathway (the CCRPI Readiness "Pathway Completion" indicator) and called
the upstream "graduation rate" label a misnomer. It is not: the bronze
CTAE state rows (97.12 / 97.75 / 98.24 for 2022-2024) match GaDOE's press
releases for the "CTAE graduation rate" — defined there as the graduation
rate of students who complete a Career Pathway — to the hundredth, and
Georgia's ESSA state plan defines the same per-area completer construct
for all four areas. The denominator is that area's pathway completers,
not the cohort; the four rates are independent (a student can complete
more than one pathway). The served prose was corrected without any change
to the values; the `pathway_completion_*` topic ids and `*_pathway_rate`
column names were kept pending a separate rename decision.

2025 refresh (2026-10-24). The 2025 workbook (cohort 2025) flows through
the shared reader with no logic change: same 9 columns, NA/TFS markers
only, no 0 cell (its only sheet is named `2023`; the year comes from
COHORT YEAR). Its World Language column has 410 numeric cells (90.91 to
100.00; state 99.39) and 293 markers (169 NA + 124 TFS -> NULL, 41.7% of
the 703 rows, in line with 2022-2024). Its state CTAE value, 98.45,
matches GaDOE's 2026-01-13 release on the cohort 2025 CTAE graduation
rate. Only the served prose (year spans, the press-release values)
changed; the contract stays 1.1.0.

All shared bronze logic lives in
``_pathway_completion_shared.build_masked_combined``: per-file reads with
read-loss/file/bronze manifest accounting, era detection, the year
cross-check, "ALL" sentinel -> NULL before zfill, detail-level derivation,
the 0-100 -> 0-1 rescale, the natural-key collision guard, defensive dedup,
geography nulling, and — critically — the JOINT 2021 all-four-zero
suppression mask. The 2021 file has no text suppression markers and encodes
"no pathway completers" as 0.0; the mask runs in two stages on the combined
four-rate frame BEFORE per-topic column selection: (1) rows where ALL FOUR
sibling rates are exactly 0 are NULLed in every column (47 rows), then (2)
per column, a surviving 2021 zero cell whose (district, school) identity
carries an NA/TFS marker in the same column in the 2022 workbook is NULLed
(2026-09-05, data review Judgment Call 1; 171 cells across the four
columns). The 9 remaining 2021 zero cells — identities absent from 2022 or
numeric there — are preserved as published. The shared module asserts the
joint row count and each column's lookback count at transform time —
replacing the retired topic's four-column `no_all_zero_pathway_rows`
contract check, which cannot exist on a single-rate table.

Key decisions (inherited from the retired transform; re-verified there
against bronze):

- **Percentage scale.** The rate ships on the 0-100 scale and is a standard
  percentage (NOT on the education domain's score/rating exception list) ->
  divided by 100 to the canonical 0-1 gold scale, ``unit: proportion`` (a
  graduation rate cannot exceed 1; bronze max is 100.0 in every year).
- **Identical row sets across siblings.** Every row identity is preserved
  in every sibling (a NULL rate is suppression, and the row keeps the
  entity in the universe), so the four gold tables have identical
  (year, district_code, school_code) row sets.
- **No demographic column** (§5: every row would be "all") and no
  topic-local categorical maps — unmapped_count == 0 by construction.
- **Quality checks:** ``one_state_row_per_year`` (bronze publishes exactly
  one state row per file) and ``no_zero_rates_from_2022`` (from 2022 the
  source suppresses with NA/TFS text markers and publishes no 0 cells, so a
  later-year 0 means the 2021 zero-encoding returned and the joint mask must
  be re-analyzed). The proportion unit auto-derives the [0, 1] range check.
- **Highest suppression of the four areas.** Many smaller schools have no
  or too few World Language pathway completers: ~41-44% of rows are NULL
  in 2022-2025 vs ~22% in 2021 (where only the masked zero cells are
  NULL: 47 joint rows + 101 lookback cells of 688). The NULL-spike check
  flags only high-side deviations from the median, so the low 2021 year
  produces no warning.
"""

import logging
from pathlib import Path

from src.etl.education.georgiainsights._pathway_completion_shared import (
    BRONZE_DIR,
    SERIES_START_LIMITATION,
    SOURCE_NAME,
    SOURCE_URL,
    build_masked_combined,
    zero_encoding_limitation,
)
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

TOPIC = "pathway_completion_world_language"
GOLD_DIR = Path("data/gold/education/pathway_completion_world_language")

# This topic's single metric — one of the four independent per-area rates
# carried by the shared bronze frame.
RATE_COLUMN = "world_language_pathway_rate"

# Gold column order. `detail_level` is carried for the per-level export
# split and dropped by export_to_parquet() (the filename encodes it).
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    RATE_COLUMN,
]


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the full bronze-to-gold pipeline for this topic."""
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    # 1. Shared bronze -> combined four-rate frame. build_masked_combined()
    # already ran the collision guard, defensive dedup, geography nulling,
    # and the two-stage 2021 zero-encoding mask (joint all-four-zero rows,
    # then the per-column 2022 NA/TFS lookback; both counts hard-asserted),
    # so this transform runs NONE of those steps itself — the 2021 mask in
    # particular is only computable across all four sibling rates, before
    # this topic's column selection.
    combined = build_masked_combined(manifest, record_masked_columns=[RATE_COLUMN])

    # 2. Select this topic's single rate (identical row set to the three
    # sibling topics — NULL rates keep their rows).
    df = combined.select(STANDARD_COLUMNS)

    # Informational NULL-rate spike check (warn only). World Language has
    # the highest suppression of the four areas (~41-44% NULL in
    # 2022-2025 vs ~22% in 2021) — low-side years are not flagged, so no
    # warning is expected.
    spikes = check_null_rate_spikes(df, [RATE_COLUMN])
    if spikes.status == "warning":
        logger.warning("NULL-rate spikes: %s", spikes.details)

    validate_output(df, required_non_null=["year", "detail_level"])

    # 3. Manifest stats on the FINAL DataFrame, then export.
    manifest.record_gold_from_dataframe(df)
    manifest.compute_metric_stats(df, [RATE_COLUMN])
    export_to_parquet(df, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)

    # 4. Contract from the in-code column declaration.
    _emit_contract_and_readme(year_range=(int(df["year"].min()), int(df["year"].max())))

    summary = manifest.tracker.summary()
    logger.info(
        "Done. Bronze rows: %s; gold rows: %s; years: %s",
        f"{summary['total_bronze']:,}",
        f"{summary['total_gold']:,}",
        summary["years_processed"],
    )

    # 5. ALWAYS LAST: validate the gold just written against the contract
    # just emitted. Raises GoldValidationError -> non-zero exit.
    run_topic_validation(GOLD_DIR)


def _emit_contract_and_readme(year_range: tuple[int, int]) -> None:
    """Emit the ODCS contract via ``write_data_dictionary``.

    Column declaration order MUST match STANDARD_COLUMNS minus
    ``detail_level`` — the contract properties (and the validator's schema
    check) follow it.
    """
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Four-year adjusted cohort graduation rate of students who completed a "
            "World Language pathway (three or more courses in a single world language) "
            "at the state, district, and school level, 2021-2025: among cohort members "
            "who completed the pathway, the share earning a regular diploma within "
            "four years. Published by GaDOE / Georgia Insights as the 'Pathways "
            "Graduation Rate'. The denominator is the pathway completers, not the "
            "whole cohort, so the rate says nothing about how many students completed "
            "the pathway; compare to the all-students rate in "
            "`graduation_rate_4_year_cohort` (pathway completers graduate at rates "
            "well above it). One of four sibling topics split from one shared Georgia "
            "Insights source — the others are `pathway_completion_advanced_academic`, "
            "`pathway_completion_ctae`, and `pathway_completion_fine_arts`. All four "
            "read the same bronze workbooks and publish identical (year, district, "
            "school) row sets, but the four per-area rates are INDEPENDENT: each has "
            "its own completer denominator and a student who completed more than one "
            "pathway is counted in each area, so the rates neither partition the "
            "cohort nor combine into an all-pathway figure. Distinct from the CCRPI "
            "Readiness 'Pathway Completion' indicator (the share of students "
            "completing any pathway, served by `ccrpi_readiness`). No demographic "
            "breakdown. Source: Georgia Insights / GaDOE."
        ),
        title="Pathway Completer Graduation Rate: World Language",
        summary=(
            "Four-year cohort graduation rate of students who completed a World "
            "Language pathway (three or more courses in one language), by school and "
            "district, 2021-2025."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "Cohort graduation year (e.g., 2024 = the 2023-2024 "
                    "graduating cohort). Sourced from the in-file COHORT "
                    "YEAR column, which equals the filename year in every "
                    "bronze file."
                ),
            },
            {
                "name": "district_code",
                "type": "string",
                "example": "625",
                "description": (
                    "GOSA district code (FK to districts dimension). "
                    "Standard 3-digit codes are zero-padded; 7-digit "
                    "state-charter network codes (e.g., '7820120') pass "
                    "through unchanged. NULL on the state-level aggregate "
                    "row."
                ),
            },
            {
                "name": "school_code",
                "type": "string",
                "example": "0411",
                "description": (
                    "4-digit GOSA school code (FK to schools dimension; "
                    "composite key with district_code). Bronze 2021-2023 "
                    "files mix 3- and 4-char school IDs; 3-char codes are "
                    "zero-padded to align with the uniformly 4-char format "
                    "of 2024-2025 ('195' -> '0195'). NULL on state- and "
                    "district-level aggregate rows."
                ),
            },
            {
                "name": RATE_COLUMN,
                "type": "float64",
                "unit": "proportion",
                "key_metric": True,
                "example": 0.9926,
                "null_meaning": (
                    "No World Language pathway completers in the cohort at this entity "
                    "(bronze 'NA' in 2022-2025) or too few completers to report "
                    "(bronze 'TFS'). In 2021 the source encoded both as 0 instead: a "
                    "2021 NULL is a zero cell masked at transform time, either jointly "
                    "(all four sibling pathway rates 0 in the row) or because the same "
                    "entity carries NA/TFS in this column in 2022 (the 2022 lookback)."
                ),
                "description": (
                    "Four-year adjusted cohort graduation rate of students who "
                    "completed a World Language pathway (three or more courses in a "
                    "single world language): among cohort members who completed the "
                    "pathway, the share earning a regular diploma within four years, "
                    "0-1 scale (bronze ships 0-100; divided by 100). The denominator "
                    "is the pathway completers, not the cohort — this is not the share "
                    "of students completing the pathway. One of four INDEPENDENT "
                    "per-area completer graduation rates published by the "
                    "pathway_completion_* sibling topics; each has its own "
                    "denominator, so the four rates cannot be summed or averaged into "
                    "an all-pathway figure. Compare to the all-students rate in "
                    "graduation_rate_4_year_cohort. Has the highest NULL rate of the "
                    "four areas (~41-44% in 2022-2025) — many smaller schools have no "
                    "or too few World Language pathway completers."
                ),
                "short_description": (
                    "Four-year graduation rate of students who completed a World "
                    "Language pathway (three or more courses in one language), on a "
                    "0-1 scale."
                ),
            },
        ],
        source=SOURCE_NAME,
        source_url=SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        # 1.1.0 (2026-09-05): the per-column 2022 lookback mask changed the
        # value of existing 2021 rows (zero cells -> NULL); same schema, so a
        # minor bump.
        version="1.1.0",
        # 2021 alone zero-encodes suppression (no NA/TFS markers); from 2022
        # the source uses text markers and publishes no 0 cells, so a
        # published 0 is a real value only from 2022 on (data review 2026-09).
        zero_is_real_from_year=2022,
        limitations=(
            "Suppressed cells are NULL (not zero). State rows have NULL district_code "
            "and school_code; district rows have NULL school_code. "
            "world_language_pathway_rate is the graduation rate of a self-selected "
            "subgroup — students who completed a World Language pathway (three or more "
            "courses in one language) — and says nothing about how many students "
            "completed the pathway; completer rates run well above the all-students "
            "rate in graduation_rate_4_year_cohort. It is one of four INDEPENDENT "
            "per-area completer graduation rates — the sibling topics "
            "pathway_completion_advanced_academic, pathway_completion_ctae, and "
            "pathway_completion_fine_arts publish the other three areas over the "
            "identical row set. Each rate has its own denominator (that area's "
            "completers) and a student who completed more than one pathway is counted "
            "in each area, so the four rates cannot be summed, averaged, or read as "
            "shares of one cohort. No completer counts (numerator or denominator) are "
            "published, so rates cannot be re-aggregated across entities or years. "
            "District and state rows are published aggregates, not roll-ups of the "
            "listed school rows — a district's rate can fall outside the range of its "
            "schools (e.g. in the sibling pathway_completion_ctae, single-school "
            "Buford City 2022: district 0.9865 vs its high school 0.991). World "
            "Language has the highest suppression of the four areas (~41-44% of rows "
            "NULL in 2022-2025). "
            + zero_encoding_limitation(
                RATE_COLUMN,
                kept=4,
                kept_detail=(
                    "This topic keeps 4: Alternative Education Center at Morgan "
                    "721/0391 and Performance Learning Center 721/0392 are absent "
                    "from 2022; Atkinson County 602 (district row) and Atkinson "
                    "County High School 602/0103 are 0 in 2021 and 1.0 in 2022."
                ),
            )
            + " Coverage is 2021-2025. "
            + SERIES_START_LIMITATION
        ),
        quality_checks=[
            {
                "name": "one_state_row_per_year",
                "description": (
                    "Every bronze file carries exactly one state aggregate "
                    "row (SYSTEM ID = 'ALL'), so gold must have exactly "
                    "one row with NULL district_code per year (verified "
                    "against all five bronze files, 2021-2025)."
                ),
                "dimension": "completeness",
                "query": (
                    "SELECT COUNT(*) FROM (SELECT year FROM {object} "
                    "GROUP BY year HAVING SUM(CASE WHEN district_code "
                    "IS NULL THEN 1 ELSE 0 END) <> 1)"
                ),
                "mustBe": 0,
            },
            {
                "name": "no_zero_rates_from_2022",
                "description": (
                    "From 2022 the source suppresses with NA/TFS text markers "
                    "and publishes no 0 cells (2021 alone zero-encodes 'no "
                    "pathway completers'; verified 0 zero cells in every "
                    "2022-2025 bronze file), so a 0 in a later year means the "
                    "encoding reverted and the joint 2021 mask must be "
                    "re-analyzed before serving."
                ),
                "dimension": "accuracy",
                "query": (
                    "SELECT COUNT(*) FROM {object} WHERE year >= 2022 "
                    f"AND {RATE_COLUMN} = 0"
                ),
                "mustBe": 0,
            },
        ],
        search_aliases={
            "en": [
                "foreign language pathway",
                "language courses",
                "second language",
                "foreign language graduates",
                "language students",
                "three language courses",
                "language credits",
            ],
            "es": [
                "idiomas extranjeros",
                "vía de idiomas",
                "lengua extranjera",
                "segundo idioma",
                "cursos de idiomas",
                "graduados de idiomas",
                "estudiantes de idiomas",
            ],
        },
    )


if __name__ == "__main__":
    main()

"""Transform shared FESR bronze into the financial_efficiency_star_rating gold topic.

The REPORT-YEAR RATING half (v2) of the education §2a split of the former
merged ``financial_efficiency_star_rating`` topic (see
``src/etl/education/gosa/_fesr_shared.py``, which owns all bronze
reading/merging and documents the split and the manifest pass-through
scoping). This topic keeps ONLY the rows an FESR publication evaluated —
district rows FY2016-FY2019 + FY2024-FY2025, school rows FY2017-FY2019 +
FY2024-FY2025 — with the star rating, the rolling-window metrics
(per_pupil_expenditure_three_year_avg, ccrpi_three_year_avg,
per_pupil_expenditure_percentile), and ``is_non_compliant``. GOSA paused the
program FY2020-FY2023: those years have NO rows here (not NULL-padded — the
annual spending panel for every fiscal year lives in the sibling
``per_pupil_expenditure`` topic, from which each rating's rolling window is
built).

School rating rows carry the rating (and compliance flag) plus, for the
2019, 2024 and 2025 reports only, the two rolling averages the school rating
was computed from (``per_pupil_expenditure_three_year_avg`` from the school
file's ``PPE_Avg``, ``ccrpi_three_year_avg`` from ``SS_Avg`` — 2026-09
review Judgment Call 1, owner-confirmed; contract 2.1.0, additive). The
2017/2018 school files publish no rolling averages, so school coverage of
those two columns is era-limited, and the PPE percentile is district-only in
every year.

FY2025 refresh (2026-10-24): the FY2025 workbooks add one report year at
both levels (window FY23+FY24+FY25, contiguous; 180 rated districts, none
non-compliant; 2,239 school rows). The shared reader gained a district and
a school ``era_2025``; this transform only extended its publication-year
quality checks (``school_rolling_only_in_2019_2024`` renamed
``school_rolling_only_in_2019_2024_2025``) and prose. No column, enum value
or grain changed, so the contract stays 2.1.0; every 2016-2024 gold row is
unchanged.

Accepted data losses of the split (signed off):

- ``ccrpi_single_score`` is DROPPED ENTIRELY from both derived topics — the
  annual CCRPI Single Score belongs to neither the spending panel nor the
  report-year rating family; CCRPI scores are served by the dedicated
  ccrpi_* topics. (The three-year CCRPI average used by the rating formula
  is kept here as ccrpi_three_year_avg.)
- The single FY2021 pause-year non-compliance flag (school 7830629/0629,
  flagged via a 'Non-Compliant' PPE sentinel in the 2021 PPE-only file) falls
  outside the publication years and is not carried — the report-year row
  structure has no FY2021 rows to attach it to. Its PPE cells are NULL in
  the sibling panel either way.
- The state-local / federal split of the school ``PPE_Avg``
  (``State_Local_Exp_PPE_Avg`` / ``Federal_Exp_PPE_Avg``) published in
  ``..._fesr_school_2019.xls``, ``..._fesr_school_2024.xls`` and
  ``..._fesr_school_2025.xlsx`` is DROPPED: it is no rating input, and in
  2019/2024 it does not reconcile to ``PPE_Avg`` (2019: 638 of 2,220 rows
  differ by more than $0.01, max $2,493.83; 2024: 319 of 2,191, max
  $134.27). The 2025 split does reconcile to cent rounding (rounded to the
  cent, 1,549 of 2,239 rows match exactly, 688 differ by $0.01 and 2 by
  $0.02), so for that file the drop rests on the no-rating-input rationale
  alone.
  Ledgered on the manifest as an acknowledged ``read_loss`` entry per file
  (``lost_rows`` 0, naming the two ``dropped_columns`` and their non-null
  cell counts).
- HISTORY: through contract 2.0.0 the school ``PPE_Avg`` / ``SS_Avg`` were
  dropped too, on a "reproducible from served data" premise the 2026-09
  review refuted — the 2019 file restates FY2017 (616 schools) and FY2018
  (543) with values the sibling panel's base-publication-wins merge
  deliberately does not serve (751 of 2,209 schools' ``PPE_Avg`` differ
  from the served three-year mean by more than $0.01; 483 by > $1, 225 by
  > $10, 38 by > $100, 6 by > $1,000; max $2,613.60), its ``SS_Avg`` rests
  on FY2017/FY2018 single scores that differ from
  ``ccrpi_scoring_by_component`` for 42 schools (61 school-year cells; max
  25.3 points), and the 2024 ``SS_Avg`` averages FY2023/FY2024 school
  single scores NO served topic carries (the 2024 ``PPE_Avg`` alone
  reproduces, max |diff| $0.004). Since 2.1.0 both are carried on the
  2019/2024 school rows, and since the FY2025 refresh on the 2025 rows too
  (the 2025 ``PPE_Avg`` also reproduces, max |diff| $0.004; its ``SS_Avg``
  averages FY2023-FY2025 single scores served nowhere else) — every
  non-null bronze cell (2019: 2,220 / 2,120; 2024: 2,191 / 2,169; 2025:
  2,239 / 2,213) lands in gold.

The 2017/2018 school files' non-numeric FESR statuses (``'.'`` listed
without a rating: 103 in 2017, 127 in 2018; ``'Non-Compliant[ in 20YY]'``:
1 in 2017, 3 in 2018) are NULLed ratings recorded on the manifest as §4b
masks per sentinel class, alongside the district 'Non-Compliant' mask
(Talbot County 730, 2018) — 234 masked school rating cells, 235 with the
district one.

Report-year school rows with no rating-family fact at all (no rating, no
flag, no rolling average — schools listed in a publication's newest-year
block without any FESR result: 32 in 2019, 84 in 2024, 37 in 2025) are
dropped and recorded on the manifest. Schools the 2019/2024/2025 files list
WITH a three-year PPE average but no rating (100 in 2019, 22 in 2024, 26 in
2025 — the publisher could not rate them for a missing single-score year,
so ``SS_Avg`` is NULL too) are KEPT: the average is a published rating
input, so those rows carry ``per_pupil_expenditure_three_year_avg`` with a
NULL rating, NULL ``ccrpi_three_year_avg`` and NULL flag. The 2025 school
file's ``note`` column only explains those missing ratings (all 63 unrated
rows, kept or dropped); it is no compliance status, so every 2025 school
row carries a NULL ``is_non_compliant``, as in 2024.

Column names: the rolling metrics carry the C-1 renames
(``per_pupil_expenditure_three_year_avg`` / ``per_pupil_expenditure_percentile``,
formerly ``ppe_three_year_avg`` / ``ppe_percentile``). No demographic
column: the source publishes no race, gender, or economic breakdowns in any
era of either family.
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

TOPIC = "financial_efficiency_star_rating"
GOLD_DIR = Path("data/gold/education/financial_efficiency_star_rating")

# Gold fact column order — the rating-family subset of the combined frame.
# `detail_level` is carried for export splitting and dropped on export.
STANDARD_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    # --- rolling-window inputs of the rating (averages: district rows every
    # year + 2019/2024/2025 school rows; percentile: district rows only) ---
    "per_pupil_expenditure_three_year_avg",
    "ccrpi_three_year_avg",
    "per_pupil_expenditure_percentile",
    # --- rating outcome (both levels) ---
    "fesr_star_rating",
    "is_non_compliant",
    # carried through, dropped on export
    "detail_level",
]

# Numeric metric columns of THIS topic (manifest stats + NULL-spike checks).
# `is_non_compliant` is boolean and excluded from numeric stats.
METRIC_COLUMNS: list[str] = [
    "per_pupil_expenditure_three_year_avg",
    "ccrpi_three_year_avg",
    "per_pupil_expenditure_percentile",
    "fesr_star_rating",
]

# A row belongs in this topic iff it carries at least one rating-family fact.
FACT_COLUMNS: list[str] = METRIC_COLUMNS + ["is_non_compliant"]


# =============================================================================
# Main pipeline
# =============================================================================


def main() -> None:
    """Run the bronze-to-gold pipeline for the report-year rating topic."""
    manifest = TransformManifest(
        topic=TOPIC, bronze_dir=shared.BRONZE_DIR, gold_dir=GOLD_DIR
    )

    # 1. Shared bronze processing (both families, all eras) — records read
    # loss, files, bronze counts, §4b masks, and overlap merges on this
    # manifest (pass-through scoping; see the shared module docstring).
    combined = shared.build_combined_frame(manifest)

    # 2. Keep only the publication (report) years — the annual panel rows for
    # every other fiscal year live in the per_pupil_expenditure topic. Any
    # rating-family fact outside the report years is a dropped outcome and is
    # logged + recorded separately (verified shape: exactly one — the FY2021
    # pause-year non-compliance sentinel, school 7830629/0629; see module
    # docstring).
    outside = combined.filter(~pl.col("year").is_in(list(shared.REPORT_YEARS)))
    dropped_outcomes = outside.filter(
        pl.any_horizontal([pl.col(c).is_not_null() for c in FACT_COLUMNS])
    )
    if dropped_outcomes.height:
        logger.warning(
            "%d non-report-year row(s) carried a rating-family fact — "
            "excluded by the report-year row structure (accepted, signed "
            "off): %s",
            dropped_outcomes.height,
            dropped_outcomes.select(
                "year", "district_code", "school_code", "is_non_compliant"
            ).to_dicts(),
        )
        for year, n in sorted(dropped_outcomes.group_by("year").len().iter_rows()):
            manifest.record_filtered(
                int(year),
                int(n),
                "pause_year_compliance_flag_dropped_outside_publication_years",
            )
    for year, n in sorted(outside.group_by("year").len().iter_rows()):
        n_plain = int(n) - int(dropped_outcomes.filter(pl.col("year") == year).height)
        if n_plain:
            manifest.record_filtered(
                int(year),
                n_plain,
                "annual_panel_row_outside_report_years_lives_in_per_pupil_expenditure",
            )
    report = combined.filter(pl.col("year").is_in(list(shared.REPORT_YEARS))).select(
        STANDARD_COLUMNS
    )

    # 3. Drop report-year rows with no rating-family fact (school rows a
    # publication listed without any FESR outcome; their spending facts live
    # in the sibling panel). A 2019/2024/2025 school row carrying only its
    # three-year PPE average is a published rating input and is kept.
    no_fact = ~pl.any_horizontal([pl.col(c).is_not_null() for c in FACT_COLUMNS])
    null_rows = report.filter(no_fact)
    if null_rows.height:
        for year, n in sorted(null_rows.group_by("year").len().iter_rows()):
            manifest.record_filtered(
                int(year),
                int(n),
                "no_rating_family_facts_row_lives_in_per_pupil_expenditure",
            )
        logger.info(
            "Dropped %d report-year row(s) with no rating-family fact "
            "(spending facts live in per_pupil_expenditure)",
            null_rows.height,
        )
        report = report.filter(~no_fact)

    # 4. Pre-export sanity. Structural NULL patterns (the percentile NULL on
    # every school row; the two averages NULL on every 2017/2018 school row)
    # are expected to trip the spike detector — logged for reviewer
    # cross-check.
    spike_result = check_null_rate_spikes(report, METRIC_COLUMNS)
    if spike_result.status == "warning":
        logger.warning(
            "NULL-rate spikes (expected structural patterns — see module "
            "docstring): %s",
            spike_result.details,
        )
    validate_output(report, required_non_null=["year", "detail_level", "district_code"])

    # 5. Manifest stats on the FINAL DataFrame, then export by detail level.
    manifest.record_gold_from_dataframe(report)
    manifest.compute_metric_stats(report, METRIC_COLUMNS)
    export_to_parquet(report, GOLD_DIR, STANDARD_COLUMNS)
    manifest.write(GOLD_DIR)

    # 6. Contract + README from the in-code column declaration.
    _emit_contract_and_readme(
        year_range=(int(report["year"].min()), int(report["year"].max()))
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
            "Governor's Office of Education and Workforce Strategy (GOEWS, "
            "formerly GOSA) Financial "
            "Efficiency Star Rating (FESR) — the program's efficiency "
            "evaluation of each rolling window, rating how much a district "
            "spends per student against its CCRPI academic results on a "
            "0.5-5.0 star scale (0.5 increments; more stars = better "
            "academic outcomes per dollar). Rows exist ONLY for the fiscal "
            "years an FESR publication evaluated: district rows FY2016-"
            "FY2019, FY2024 and FY2025 (one per traditional Georgia system, "
            "with the three-year rolling per-pupil-expenditure average, the "
            "three-year CCRPI average, and the PPE percentile the rating is "
            "built from), and school rows FY2017-FY2019, FY2024 and FY2025 "
            "(the rating plus, for the 2019, 2024 and 2025 reports only, the "
            "school's own three-year PPE average and three-year CCRPI "
            "average the rating "
            "was computed from — the publisher's inputs, which differ from "
            "what the per_pupil_expenditure and ccrpi_scoring_by_component "
            "topics would reproduce, see limitations; the 2017/2018 school "
            "files publish no rolling averages). "
            "GOSA paused the program "
            "FY2020-FY2023, so those years have no rows. The FY2024 report "
            "revived the rating with a non-contiguous FY19+FY23+FY24 "
            "window; the FY2025 report (school year 2024-25) uses the "
            "contiguous FY23+FY24+FY25 window. The underlying annual "
            "spending panel (total/federal/"
            "state-local expenditures, FTE enrollment, per-pupil expenditure "
            "for every fiscal year) now lives in the sibling "
            "per_pupil_expenditure topic, from which each rating's rolling "
            "window is built."
        ),
        title="Financial Efficiency Star Rating (FESR)",
        summary=(
            "0.5-5 star financial efficiency ratings — spending versus "
            "academic outcomes — for Georgia school districts and schools in "
            "FESR publication years (2016-2019, 2024-2025)."
        ),
        columns=[
            {
                "name": "year",
                "type": "int32",
                "nullable": False,
                "example": 2024,
                "description": (
                    "Fiscal year the FESR publication treats as its newest "
                    "(rated) year (FY2025 = school year 2024-25). Only "
                    "publication years exist in this topic: 2016-2019, 2024 "
                    "and 2025 for districts, 2017-2019, 2024 and 2025 for "
                    "schools (the program paused FY2020-FY2023 — those years "
                    "have no rows)."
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
                "name": "per_pupil_expenditure_three_year_avg",
                "type": "float64",
                "unit": "currency",
                "example": 9024.04,
                "null_meaning": (
                    "Populated on district rows in every publication year "
                    "(except Talbot County 730's masked 2018 cell) and on "
                    "school rows in 2019, 2024 and 2025 only: NULL on every "
                    "2017/2018 school row (those files publish no rolling "
                    "averages) and on the one 2019 school row the publisher "
                    "listed without an average (Cirrus Charter 7830611/0611, "
                    "flagged non-compliant)."
                ),
                "description": (
                    "Three-year rolling average per-pupil expenditure "
                    "(nominal dollars) over the publication's window — a "
                    "rating input. FY2024's window is non-contiguous "
                    "(FY19+FY23+FY24); FY2025's is FY23+FY24+FY25. District "
                    "rows every year; school rows 2019, 2024 and 2025 only "
                    "(bronze PPE_Avg). The school values are the publisher's "
                    "own rating inputs, NOT always the mean of the "
                    "per_pupil_expenditure topic's served yearly school "
                    "values: the 2019 file computed them from restated "
                    "FY2017/FY2018 figures the sibling's base-publication-"
                    "wins merge deliberately does not serve, so 751 of 2,209 "
                    "schools differ from the served three-year mean by more "
                    "than $0.01 (max $2,613.60); the 2024 and 2025 values "
                    "equal the served three-year mean of their window (max "
                    "difference $0.004). Very small or special-purpose "
                    "schools carry extreme values, preserved as published: "
                    "the maximum, $237,664.29 (2025), is Oakland Meadow "
                    "School (667/0708, 64 FTE that year), and Dooly County "
                    "Prep Academy (646/0205), which had 1 FTE student "
                    "($243,148.59 per pupil) in FY2025, has a 2025 average "
                    "of $105,526.08. 8 school rows here are schools with 10 "
                    "or fewer FTE "
                    "students in the report year (3 of them carry an "
                    "average, none a rating); check fte_enrollment in "
                    "per_pupil_expenditure before ranking schools. The "
                    "yearly per-pupil values live in the sibling "
                    "per_pupil_expenditure topic."
                ),
            },
            {
                "name": "ccrpi_three_year_avg",
                "type": "float64",
                "unit": "score",
                # No value_max: three 2019 school averages overshoot 100
                # (points-era bonus in their FY2017 single score) — the
                # ccrpi_three_year_avg_within_ccrpi_scale check bounds the
                # column instead (0-100, 110 on 2019 school rows), matching
                # the ccrpi_scoring_by_component precedent.
                "value_min": 0,
                "example": 71.2,
                "null_meaning": (
                    "Populated on every district row and on school rows in "
                    "2019, 2024 and 2025 only, for the schools the publisher "
                    "rated (2,120 in 2019, 2,169 in 2024, 2,213 in 2025): "
                    "NULL on every 2017/2018 school row (no rolling averages "
                    "published) and on the 2019/2024/2025 school rows listed "
                    "with a PPE average but no CCRPI average (100 in 2019, 22 "
                    "in 2024, 26 in 2025 — a single-score year was missing, "
                    "so no rating was issued either)."
                ),
                "description": (
                    "Three-year rolling average of the CCRPI Single Score "
                    "(0-100 scale) over the publication's window — the "
                    "academic-outcome input of the rating. District rows "
                    "every year; school rows 2019, 2024 and 2025 only "
                    "(bronze SS_Avg). The school values are the publisher's "
                    "own inputs: the 2019 values rest on FY2017/FY2018 "
                    "single scores that differ from ccrpi_scoring_by_component "
                    "for 42 schools (61 school-year cells; max 25.3 points), "
                    "and the 2024 and 2025 values average FY2023-FY2025 "
                    "school single scores no other served topic carries. "
                    "Three 2019 school "
                    "values overshoot 100 (100.2-101.1) because their FY2017 "
                    "single score carried points-era bonus points (max "
                    "108.2, the same overshoot ccrpi_scoring_by_component "
                    "serves); a quality check bounds the column to 0-100 "
                    "everywhere else and to 110 on 2019 school rows."
                ),
            },
            {
                "name": "per_pupil_expenditure_percentile",
                "type": "int64",
                "unit": "percentile",
                "example": 76,
                "null_meaning": (
                    "Populated on DISTRICT rows only (except Talbot County "
                    "730's masked 2018 cell); NULL on every school row — the "
                    "school files publish no percentile."
                ),
                "description": (
                    "Percentile rank (1-100 integer) of the district's "
                    "per_pupil_expenditure_three_year_avg among all 180 "
                    "Georgia districts in the same publication — "
                    "population-based, not a national percentile. Higher = "
                    "more spending per pupil. District-detail rows only "
                    "(enforced by a quality check); the only rolling metric "
                    "never published at the school level."
                ),
            },
            {
                "name": "fesr_star_rating",
                "type": "float64",
                "unit": "rating",
                "value_min": 0.5,
                "value_max": 5,
                "key_metric": True,
                "label": "FESR Star Rating",
                "example": 3.5,
                "short_description": (
                    "Financial efficiency star rating, 0.5-5.0 in half-star "
                    "steps — more stars mean better academic outcomes per "
                    "dollar spent."
                ),
                "null_meaning": (
                    "NULL where the publisher issued a 'Non-Compliant' "
                    "status (is_non_compliant=true) or no rating (the "
                    "2017/2018 school-file '.' sentinel) instead of a "
                    "numeric rating, and on the 2019/2024/2025 school rows "
                    "the publisher listed with a three-year PPE average but "
                    "could not rate (100 in 2019, 22 in 2024, 26 in 2025; "
                    "missing single-score year)."
                ),
                "description": (
                    "Financial Efficiency Star Rating in 0.5 increments. "
                    "Districts: observed 1.0-5.0; schools: 0.5-5.0 (the "
                    "value range spans both levels). Half-steps enforced by "
                    "a quality check. Bronze stores it as numbers in the "
                    "2016-2018 and 2025 district files and the 2019/2024/2025 "
                    "school files, as text in the 2019/2024 district files, "
                    "and as numbers mixed with text status sentinels in the "
                    "2017/2018 school files (and the 2018 district file); "
                    "non-numeric "
                    "publisher statuses (district 'Non-Compliant'; school "
                    "'.', 'Non-Compliant[ in 20YY]') are NULLed here, with "
                    "non-compliance preserved via is_non_compliant; the "
                    "masked cells are ledgered per sentinel class in "
                    "_transform_manifest.json masked_values (school: 103 "
                    "'.' + 1 non-compliant in 2017, 127 '.' + 3 "
                    "non-compliant in 2018; district: 1 non-compliant in "
                    "2018)."
                ),
            },
            {
                "name": "is_non_compliant",
                "type": "boolean",
                "exclude_from_grain": True,
                "example": False,
                "null_meaning": (
                    "NULL where the publication issued no compliance status "
                    "at all — the numeric-FESR school files (2019/2024/2025) "
                    "publish a rating with no status column (the 2024/2025 "
                    "files' note column only explains a missing rating), so "
                    "EVERY school row from those files carries NULL, rated or "
                    "not (2,220 rows in 2019, 2,191 in 2024, 2,239 in 2025); "
                    "the sole exception is the one 2019 school flagged by "
                    "that file's note column, which carries TRUE."
                ),
                "short_description": (
                    "True when the district or school was flagged "
                    "non-compliant with financial reporting (no star rating "
                    "issued); false otherwise — including rows the "
                    "publisher listed without issuing a rating, so false "
                    "does not guarantee a published rating."
                ),
                "description": (
                    "FESR publication outcome: true when the source flags "
                    "the entity non-compliant (no star rating exists, so "
                    "fesr_star_rating is NULL — enforced by a quality "
                    "check); false when the publisher processed the entity "
                    "normally; NULL when no outcome was published. The "
                    "false/NULL boundary is ERA-DEPENDENT, faithful to "
                    "bronze (same behavior as the pre-split approved "
                    "topic): the 2017/2018 school files publish an explicit "
                    "status column, so rated rows AND the '.' "
                    "listed-without-rating rows (103 in 2017, 127 in 2018) "
                    "carry false; the 2019/2024/2025 numeric school files "
                    "publish no status, so rated rows carry NULL. A "
                    "school's 2018-file 'Non-Compliant in 2017' sentinel "
                    "is served on both the 2017 and 2018 rows (Cirrus "
                    "Charter 7830611/0611), as the publisher restated it. "
                    "Districts: the 2018 report's 'Non-Compliant' status "
                    "(Talbot County 730); every other district row is false "
                    "(no district is non-compliant in 2025). The FY2021 "
                    "pause-year "
                    "PPE-sentinel flag (7830629/0629) falls outside the "
                    "publication years and is not carried (see "
                    "limitations)."
                ),
            },
        ],
        source=shared.SOURCE_NAME,
        source_url=shared.SOURCE_URL,
        update_frequency="annual",
        year_range=year_range,
        partitioned_by=["year"],
        suppressed_to_null=False,
        # 2.1.0 (additive): per_pupil_expenditure_three_year_avg and
        # ccrpi_three_year_avg populated on the 2019/2024 school rows (2026-09
        # review Judgment Call 1); the ccrpi average's value_max dropped for
        # the points-era overshoot. No column added, renamed, or retyped.
        version="2.1.0",
        limitations=(
            "Rows exist only for FESR publication years — district rows "
            "FY2016-FY2019, FY2024 and FY2025, school rows FY2017-FY2019, "
            "FY2024 and FY2025. GOSA paused the program FY2020-FY2023: those "
            "years have NO rows (they are not NULL-padded), and "
            "year-over-year comparisons across the pause span a five-year "
            "gap and a methodology revision (the FY2024 rating uses a "
            "non-contiguous FY19+FY23+FY24 window; the FY2025 rating the "
            "contiguous FY23+FY24+FY25 window, so the 2024 and 2025 windows "
            "share two fiscal years). Two detail levels (district, school) "
            "in one fact table, split by parquet filename; school_code is "
            "NULL on district rows. The rolling-window metrics are carried "
            "on district rows in every publication year; on school rows, "
            "per_pupil_expenditure_three_year_avg and ccrpi_three_year_avg "
            "are populated for the 2019, 2024 and 2025 reports only (the "
            "2017/2018 school files publish no rolling averages) and "
            "per_pupil_expenditure_percentile never (district-only). The "
            "school averages are the publisher's own rating inputs and "
            "differ from what the sibling topics would reproduce — do not "
            "rebuild them from per_pupil_expenditure or "
            "ccrpi_scoring_by_component: the 2019 workbook computed both "
            "from its own restated FY2017/FY2018 school values, which the "
            "per_pupil_expenditure topic's base-publication-wins merge "
            "deliberately does not serve, so 751 of 2,209 schools' PPE "
            "averages differ from the served three-year mean by more than "
            "$0.01 (483 by more than $1, 38 by more than $100, 6 by more "
            "than $1,000; max $2,613.60), and 42 schools' CCRPI averages use "
            "single scores that differ from ccrpi_scoring_by_component (61 "
            "school-year cells; max 25.3 points); the 2024 and 2025 "
            "workbooks' PPE averages do equal the served three-year means of "
            "their windows (max difference $0.004), but their CCRPI averages "
            "rest on FY2023-FY2025 school single scores that no other served "
            "topic carries (this topic is their only served form). The "
            "state-local/federal split of the school PPE average is not "
            "carried (no rating input; in the 2019 and 2024 files it does "
            "not reconcile to the average, in 2025 it does to cent "
            "rounding). Report-year school rows with no rating-family fact "
            "at all are omitted (32 in 2019, 84 in 2024, 37 in 2025; their "
            "spending facts live in the per_pupil_expenditure topic), while "
            "schools listed with a three-year PPE average but no rating are "
            "kept (100 in 2019, 22 in 2024, 26 in 2025; fesr_star_rating and "
            "ccrpi_three_year_avg NULL). The single FY2021 pause-year "
            "non-compliance flag (school 7830629/0629) is not carried — it "
            "falls outside the publication-year row structure. The annual "
            "spending panel behind the ratings (expenditures, FTE "
            "enrollment, per-pupil expenditure, FY2014-FY2025) lives in the "
            "sibling "
            "per_pupil_expenditure topic; the former merged topic's "
            "ccrpi_single_score column was dropped from both derived topics "
            "in the v2 split (annual CCRPI scores are served by the ccrpi_* "
            "topics). FESR methodology evolved across publications; "
            "cross-year comparisons should account for GOSA-documented "
            "methodology drift. No cell-level small-cell suppression exists "
            "in this source; NULLs are structural, never suppression."
        ),
        tags=SOURCE_TAGS,
        quality_checks=_quality_checks(),
        search_aliases={
            "en": [
                "spending efficiency",
                "value for money",
                "spending versus results",
                "cost effectiveness",
                "bang for the buck",
                "financial star rating",
                "money well spent",
                "school efficiency rating",
            ],
            "es": [
                "eficiencia del gasto",
                "eficiencia financiera",
                "relación calidad-precio",
                "gasto frente a resultados",
                "calificación por estrellas",
                "dinero bien gastado",
                "rendimiento del gasto",
                "costo-efectividad",
            ],
        },
    )


def _quality_checks() -> list[dict]:
    """Cross-column invariants of the report-year rating topic (§15b).

    Level-specific checks discriminate detail by the geography-key NULL
    pattern (school ⟺ school_code IS NOT NULL; district ⟺ school_code IS
    NULL). Range checks (unit-derived) are emitted automatically and not
    duplicated here.
    """
    return [
        # --- rating outcome (both levels) ---
        {
            "name": "fesr_star_rating_half_step",
            "description": (
                "fesr_star_rating is a half-step rating: 2x the value is a "
                "whole number (0.5 increments)."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE fesr_star_rating IS NOT "
                "NULL AND (fesr_star_rating * 2) != ROUND(fesr_star_rating * 2)"
            ),
            "mustBe": 0,
        },
        {
            "name": "non_compliant_implies_no_rating",
            "description": (
                "Co-null rule: is_non_compliant = TRUE implies "
                "fesr_star_rating IS NULL (a non-compliant outcome replaces "
                "the star rating) at both detail levels."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE is_non_compliant = TRUE "
                "AND fesr_star_rating IS NOT NULL"
            ),
            "mustBe": 0,
        },
        # --- report-year row structure (the v2 structural fact) ---
        {
            "name": "rows_only_in_publication_years",
            "description": (
                "Structural fact of the v2 shape: rows exist for exactly the "
                "six FESR publication years {2016, 2017, 2018, 2019, 2024, "
                "2025} — no row outside them (program paused FY2020-FY2023) "
                "and none of the six missing."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT (SELECT COUNT(*) FROM {object} WHERE year NOT IN "
                "(2016, 2017, 2018, 2019, 2024, 2025)) + ABS(6 - (SELECT "
                "COUNT(DISTINCT year) FROM {object}))"
            ),
            "mustBe": 0,
        },
        {
            "name": "school_rows_only_in_school_publication_years",
            "description": (
                "The school level starts FY2017: school rows exist only in "
                "{2017, 2018, 2019, 2024, 2025} (FY2016 is district-only)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NOT NULL "
                "AND year NOT IN (2017, 2018, 2019, 2024, 2025)"
            ),
            "mustBe": 0,
        },
        # --- rolling-window metrics: level x era structure ---
        {
            "name": "percentile_district_only",
            "description": (
                "per_pupil_expenditure_percentile is district-only and must "
                "be NULL on every school row (school_code IS NOT NULL) — no "
                "school file publishes a percentile."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NOT NULL "
                "AND per_pupil_expenditure_percentile IS NOT NULL"
            ),
            "mustBe": 0,
        },
        {
            # Renamed 2026-10-24 from school_rolling_only_in_2019_2024: the
            # 2025 school file publishes the averages too.
            "name": "school_rolling_only_in_2019_2024_2025",
            "description": (
                "The school-level three-year averages "
                "(per_pupil_expenditure_three_year_avg, ccrpi_three_year_avg) "
                "exist only where the school files publish them: NULL on "
                "every school row outside report years 2019, 2024 and 2025 "
                "(the 2017/2018 school files carry no rolling averages). "
                "Every non-null bronze cell is carried — 2019: PPE_Avg 2,220 "
                "/ SS_Avg 2,120; 2024: 2,191 / 2,169; 2025: 2,239 / 2,213."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NOT NULL "
                "AND year NOT IN (2019, 2024, 2025) AND "
                "(per_pupil_expenditure_three_year_avg IS NOT NULL OR "
                "ccrpi_three_year_avg IS NOT NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "school_rating_implies_rolling_avgs_present",
            "description": (
                "On 2019/2024/2025 school rows a published star rating was "
                "computed from the two averages, so a non-NULL "
                "fesr_star_rating implies per_pupil_expenditure_three_year_avg "
                "and ccrpi_three_year_avg are both populated (verified in "
                "bronze: no rated row lacks either average in any of the "
                "three files)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NOT NULL "
                "AND year IN (2019, 2024, 2025) AND fesr_star_rating IS NOT "
                "NULL AND (per_pupil_expenditure_three_year_avg IS NULL OR "
                "ccrpi_three_year_avg IS NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "ccrpi_three_year_avg_within_ccrpi_scale",
            "description": (
                "ccrpi_three_year_avg sits on the CCRPI 0-100 scale on every "
                "district row and on 2024/2025 school rows; 2019 school rows may "
                "overshoot to at most 110 because their FY2017 single score "
                "carried points-era bonus points (three schools, 100.2-101.1; "
                "FY2017 school single scores max 108.2). Replaces the "
                "unit-derived [0, 100] range check the overshoot would fail."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE ccrpi_three_year_avg IS "
                "NOT NULL AND (ccrpi_three_year_avg < 0 OR "
                "ccrpi_three_year_avg > CASE WHEN school_code IS NOT NULL AND "
                "year = 2019 THEN 110 ELSE 100 END)"
            ),
            "mustBe": 0,
        },
        {
            "name": "district_rating_implies_window_metrics_present",
            "description": (
                "On district rows, a published star rating is computed from "
                "the rolling window, so a non-NULL fesr_star_rating implies "
                "per_pupil_expenditure_three_year_avg, ccrpi_three_year_avg, "
                "and per_pupil_expenditure_percentile are all populated on "
                "the same row."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NULL AND "
                "fesr_star_rating IS NOT NULL AND "
                "(per_pupil_expenditure_three_year_avg IS NULL OR "
                "ccrpi_three_year_avg IS NULL OR "
                "per_pupil_expenditure_percentile IS NULL)"
            ),
            "mustBe": 0,
        },
        {
            "name": "percentile_monotone_in_ppe_three_year_avg",
            "description": (
                "per_pupil_expenditure_percentile is the rank of "
                "per_pupil_expenditure_three_year_avg within the publication: "
                "for any two district rows of the same year, a higher "
                "three-year average never carries a lower percentile (0 "
                "inversions and 100 distinct percentile values verified in "
                "every publication year). Guards a future workbook that swaps "
                "or re-suffixes the PPE_Avg/PPE_pctl header pair, which the "
                "range, half-step, and 180-row checks would not catch."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} a JOIN {object} b "
                "ON a.year = b.year AND a.school_code IS NULL "
                "AND b.school_code IS NULL "
                "WHERE a.per_pupil_expenditure_three_year_avg > "
                "b.per_pupil_expenditure_three_year_avg "
                "AND a.per_pupil_expenditure_percentile < "
                "b.per_pupil_expenditure_percentile"
            ),
            "mustBe": 0,
        },
        {
            "name": "district_rating_or_flag_present",
            "description": (
                "Every district row carries an FESR outcome: a numeric star "
                "rating or is_non_compliant = TRUE (verified: all 180 "
                "districts in every publication year)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NULL AND "
                "fesr_star_rating IS NULL AND "
                "(is_non_compliant IS NULL OR is_non_compliant = FALSE)"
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
        {
            "name": "district_universe_180_per_year",
            "description": (
                "The 180-district universe (codes 601-793) is identical in every "
                "district publication - the percentile denominator and the district "
                "universe the contract prose asserts. Exactly 180 district rows per "
                "publication year (holds in 2016-2019, 2024 and 2025)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS n FROM {object} "
                "WHERE school_code IS NULL GROUP BY year) WHERE n <> 180"
            ),
            "mustBe": 0,
        },
    ]


if __name__ == "__main__":
    main()

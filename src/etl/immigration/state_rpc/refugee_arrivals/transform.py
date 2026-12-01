"""Transform RPC "Refugee Arrivals by State and Nationality" reports into gold.

Source: the U.S. Department of State's Refugee Processing Center (Bureau of
Population, Refugees, and Migration) publishes, for every federal fiscal year,
the count of refugees resettled in each state by nationality. Bronze holds the
fourteen year-end reports FY2012-FY2025 (7 .xls, 2 .xlsx, 5 PDFs) and the
FY2026 fiscal-year-to-date report (through 2026-08-31). Gold carries Georgia
only: one row per fiscal year x nationality, plus Georgia's total
(`nationality = 'all'`).

Measure family (data-cleaning-standards §2a): ONE. The event is a refugee's
arrival for resettlement, counted in the state of placement / destination.
`num_arrivals` (unit count; the topic IS the headcount) is the only metric.
The structure doc proposed `num_refugee_arrivals`; the topic guidance names
it `num_arrivals`, which is used. The FY2021+ month columns are the same
measure at a finer grain; the Excel `Cumulative Total` column duplicates
`FY 20xx`.

Gold shape (topic guidance, Shane 2026-09-23):

- **state rows only** (`county_fips` NULL; `states.parquet`). RPC publishes
  no county or city in this report.
- `year` = the **federal fiscal year**, with no `month` (domain rule for
  legal-status topics). The FY2021+ monthly columns are read and used to
  verify every row; the sibling topic `refugee_arrivals_monthly` publishes
  them by calendar month through this module's reader and gates.
- `nationality` = a topic-local vocabulary of every nationality that appears
  in ANY Georgia row across the years (68 values) plus `all`. The grid is
  complete: every vocabulary value x every year, 0 where RPC lists no row
  (RPC prints only non-empty rows and every year's rows reconcile to the
  total, so an absent nationality had no arrivals; `zero_is_real=True`).
  There is one categorical, so there is no crossing budget and no `other`
  bucket (a deviation from the structure doc's "top-N + other" proposal).

Where the numbers come from (`_extract.py` holds the readers)
-------------------------------------------------------------
- X1/X2 Excel (FY2012-FY2020): state total row + nationality rows; the
  `FY 20xx` and `Cumulative Total` columns must be identical.
- P1/P3/P4 Tableau text layers (FY2021, FY2023, FY2025, FY2026): only the
  band between each page's column header and footer is read (Tableau's
  invisible page-break copies sit outside it), rows are joined across page
  breaks and de-duplicated on (state, nationality, values).
- P1-image/P2 OCR (FY2022 page images, FY2024 Type 3 fonts): pages rendered
  at 300 dpi, tesseract psm 6, read up to the end of Georgia's block; damaged
  cells are re-read with digit-only OCR and a row is accepted only when
  exactly one reading makes its months sum to its total. A row that stays
  doubtful would be published as NULL with the Georgia total kept; none does.
  OCR output is cached outside bronze (`OCR_CACHE_DEFAULT`, overridable with
  `REFUGEE_ARRIVALS_OCR_CACHE`), keyed by the bronze SHA-256.

Every report is reconciled before any Georgia value is used: text layers and
spreadsheets must reconcile NATIONALLY (each state total = its rows; state
totals and all rows = the national total) and every PDF row's months must sum
to its total. Then the Georgia gates, all hard failures: Georgia's total per
year equals `EXPECTED_GEORGIA_TOTALS` (the structure doc's series), the
national total equals `EXPECTED_NATIONAL_TOTALS`, the number of Georgia
nationalities per year equals `EXPECTED_NATIONALITY_COUNTS`, every
nationality value the doc lists (`EXPECTED_NATIONALITY_VALUES`) matches, and
Georgia's rows sum to Georgia's total. FY2025 prints no state total rows:
its `all` row is the sum of Georgia's de-duplicated nationality rows.

Nationality labels (`NATIONALITY_TOKENS`, `LABEL_VARIANTS`): an explicit,
fail-closed map from RPC's printed label to the token. The FY2021-FY2023
truncations (`Central African..`, `Dem. Rep. Con..`, `Republic of Sou..`,
`Sri Lanka (Ceyl..`) and `The Gambia` resolve to the full label first (each
truncation is checked to be a prefix of its label); an unseen label stops the
run through the manifest's unmapped guard. `congo` (Republic of the Congo)
stays distinct from `dem_rep_congo`, `sudan` from `republic_of_south_sudan`.
Only `Palestine` occurs in Georgia rows (RPC's separate `Gaza Strip` label
never does), so no Gaza/Palestine decision arises. The country Georgia would
be `georgia_country`; it never occurs in a Georgia row.

Dedup tie-break: the LATEST report for a fiscal year wins (highest period
end, then data-pull date): RPC's reports are cumulative within the fiscal
year and later ones reconcile earlier months, so a year-end report supersedes
a year-to-date one. The rule is applied explicitly at file level
(`select_reports`) before the collision guard; `deduplicate_by_levels(...,
sort_col="_report_as_of")` encodes the same rule as a safety net. Today every
fiscal year has exactly one report, so both are no-ops.

§4b: no masks. Every value is a non-negative integer count that reconciles.
No suppression: RPC publishes exact counts down to 1; the topic is a published
government aggregate, listed in `IMMIGRATION_DOMAIN_CONFIG
["disclosure_control"]["exempt_topics"]`.

Quality checks authored (§15b): `all` = sum of the nationality rows per year;
the complete grid per year; `county_fips` always NULL; no NULL count outside
the recorded doubtful cells (none); Georgia's `all` rows equal RPC's published
totals for exactly the expected fiscal years.

Usage:
    uv run python -m src.etl.immigration.state_rpc.refugee_arrivals.transform
"""

from __future__ import annotations

import logging
import re
import shutil
from datetime import date
from pathlib import Path

import polars as pl

from src.etl.immigration.state_rpc.refugee_arrivals import _extract as ex
from src.utils.metadata import write_data_dictionary
from src.utils.readers import list_bronze_files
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

TOPIC = "refugee_arrivals"
BRONZE_DIR = Path("data/bronze/immigration/state_rpc/refugee_arrivals")
GOLD_DIR = Path("data/gold/immigration/refugee_arrivals")
BRONZE_EXTENSIONS = [".xls", ".xlsx", ".pdf"]
SOURCE_URL = "https://www.rpc.state.gov/archives"
# OCR renders and readings (derived, never bronze). `__pycache__/` is
# gitignored; REFUGEE_ARRIVALS_OCR_CACHE overrides the location.
OCR_CACHE_DEFAULT = Path(__file__).parent / "__pycache__" / "ocr_cache"
TARGET_STATE = "Georgia"
ALL = "all"
# "FY 2024 Arrivals by State ..." - the fiscal year in the publisher's
# filename, checked against the title (the FY2026 YTD file has none).
FILENAME_FY_RE = re.compile(r"^FY (\d{4}) ")

# =============================================================================
# 2. Nationality vocabulary
# =============================================================================

# RPC's full nationality label -> gold token, for every nationality that has
# at least one Georgia arrival in some year. `Georgia` (the country) is kept
# for the naming rule only: it occurs as a nationality in other states' rows
# (FY2012-16, FY2018-19, FY2025) but never in Georgia's.
NATIONALITY_TOKENS: dict[str, str] = {
    "Afghanistan": "afghanistan",
    "Algeria": "algeria",
    "Bangladesh": "bangladesh",
    "Belarus": "belarus",
    "Bhutan": "bhutan",
    "Burma": "burma",
    "Burundi": "burundi",
    "Cambodia": "cambodia",
    "Cameroon": "cameroon",
    "Central African Republic": "central_african_republic",
    "Chad": "chad",
    "China": "china",
    "Colombia": "colombia",
    "Congo": "congo",  # Republic of the Congo (Brazzaville)
    "Cuba": "cuba",
    "Dem. Rep. Congo": "dem_rep_congo",  # Democratic Republic of the Congo
    "Ecuador": "ecuador",
    "Egypt": "egypt",
    "El Salvador": "el_salvador",
    "Eritrea": "eritrea",
    "Ethiopia": "ethiopia",
    "Gambia": "gambia",
    "Georgia": "georgia_country",
    "Ghana": "ghana",
    "Guatemala": "guatemala",
    "Guinea": "guinea",
    "Haiti": "haiti",
    "Honduras": "honduras",
    "India": "india",
    "Indonesia": "indonesia",
    "Iran": "iran",
    "Iraq": "iraq",
    "Ivory Coast": "ivory_coast",
    "Jamaica": "jamaica",
    "Kazakhstan": "kazakhstan",
    "Kenya": "kenya",
    # `north_korea` pairs with the domain's shared `south_korea` token.
    "Korea, North": "north_korea",
    "Kuwait": "kuwait",
    "Kyrgyzstan": "kyrgyzstan",
    "Liberia": "liberia",
    "Mali": "mali",
    "Moldova": "moldova",
    "Mongolia": "mongolia",
    "Nepal": "nepal",
    "Nicaragua": "nicaragua",
    "Niger": "niger",
    "Nigeria": "nigeria",
    "Pakistan": "pakistan",
    "Palestine": "palestine",
    "Republic of South Sudan": "republic_of_south_sudan",
    "Russia": "russia",
    "Rwanda": "rwanda",
    "Senegal": "senegal",
    "Sierra Leone": "sierra_leone",
    "Somalia": "somalia",
    "South Africa": "south_africa",
    "Sri Lanka (Ceylon)": "sri_lanka",
    "Sudan": "sudan",
    "Syria": "syria",
    "Thailand": "thailand",
    "Togo": "togo",
    "Turkey": "turkey",
    "Uganda": "uganda",
    "Ukraine": "ukraine",
    "Uzbekistan": "uzbekistan",
    "Venezuela": "venezuela",
    "Vietnam": "vietnam",
    "Yemen": "yemen",
    "Zimbabwe": "zimbabwe",
}
# Printed spellings that differ from the full label. The FY2021-FY2023
# Tableau column truncates long labels with `..`; FY2024 prints `The Gambia`
# where the Excel era prints `Gambia`. (`Burkina Faso (..` also exists in
# those reports but never in a Georgia row.)
LABEL_VARIANTS: dict[str, str] = {
    "Central African..": "Central African Republic",
    "Dem. Rep. Con..": "Dem. Rep. Congo",
    "Republic of Sou..": "Republic of South Sudan",
    "Sri Lanka (Ceyl..": "Sri Lanka (Ceylon)",
    "The Gambia": "Gambia",
}
# The one raw -> token map recorded on the manifest: full labels, variants,
# and the state `Total` row label, which becomes `all`.
RAW_LABEL_MAP: dict[str, str] = {
    **NATIONALITY_TOKENS,
    **{v: NATIONALITY_TOKENS[full] for v, full in LABEL_VARIANTS.items()},
    ex.TOTAL: ALL,
}

# What `nationality` means, and why FY2021's new header is not a series break.
# The FY2012-FY2020 spreadsheets head the column `Nationality`, the FY2021+
# PDFs `PA Nationality`. RPC's archives page describes the whole series (FY2012
# onward) as broken down by "primary applicant nationality", and the bronze
# shows no break at FY2021: both eras count every individual (national totals
# 11,814 in FY2020 and 11,411 in FY2021, RPC's admissions totals), and the
# national nationality profile tracks arrival volume across the change (55
# nationalities in FY2020, 50 in FY2021; 77 in FY2017, 75 in FY2023), with
# the same small counts for camp-host nationalities (Kenya, Uganda, Nepal,
# Rwanda) on both sides. Checked 2026-09-25 from every complete report.
NATIONALITY_BASIS = (
    "nationality is the principal (primary) applicant's nationality: RPC"
    " counts every arriving refugee, family members included, under the"
    " nationality of the principal applicant on the case, so a family member"
    " of another nationality is counted under the principal's. The FY2021+"
    " reports head the column 'PA Nationality' and the FY2012-FY2020"
    " spreadsheets 'Nationality', but RPC describes the whole series (FY2012"
    " onward) as broken down by primary applicant nationality, and the reports"
    " show no change of basis at FY2021: both eras count every individual (the"
    " national totals are RPC's admissions totals), and the national spread of"
    " nationalities tracks arrival volume across the change (55 nationalities"
    " in FY2020 and 50 in FY2021; 77 in FY2017 and 75 in FY2023). RPC does not"
    " state the basis inside the FY2012-FY2020 files themselves."
)

# =============================================================================
# 3. Expected values (bronze-data-structure.md; the parse assertions)
# =============================================================================

# Georgia's total per fiscal year (Summary table). A year missing here stops
# the run: a new report must be read against the source first.
EXPECTED_GEORGIA_TOTALS: dict[int, int] = {
    2012: 2_520,
    2013: 2_710,
    2014: 2_694,
    2015: 2_889,
    2016: 3_017,
    2017: 1_872,
    2018: 829,
    2019: 1_189,
    2020: 375,
    2021: 385,
    2022: 818,
    2023: 2_227,
    2024: 3_227,
    2025: 1_442,
    2026: 286,
}
# The national total of each report (Summary table, "U.S. total").
EXPECTED_NATIONAL_TOTALS: dict[int, int] = {
    2012: 58_238,
    2013: 69_926,
    2014: 69_987,
    2015: 69_933,
    2016: 84_994,
    2017: 53_716,
    2018: 22_491,
    2019: 30_000,
    2020: 11_814,
    2021: 11_411,
    2022: 25_465,
    2023: 60_014,
    2024: 100_034,
    2025: 38_102,
    2026: 12_904,
}
# Georgia nationalities with arrivals per year (Categorical Columns). The doc
# prints 35 for FY2023, but its own FY2023 list names 33 nationalities that
# sum to 2,227, and the report's Georgia block has 33 rows: 33 is pinned.
EXPECTED_NATIONALITY_COUNTS: dict[int, int] = {
    2012: 28,
    2013: 25,
    2014: 30,
    2015: 33,
    2016: 31,
    2017: 34,
    2018: 23,
    2019: 30,
    2020: 20,
    2021: 21,
    2022: 24,
    2023: 33,
    2024: 42,
    2025: 31,
    2026: 1,
}
# Every per-nationality value the structure doc lists, keyed by the label as
# printed (FY2020's list is partial in the doc; the rest are complete).
# fmt: off
EXPECTED_NATIONALITY_VALUES: dict[int, dict[str, int]] = {
    2015: {
        "Afghanistan": 32, "Bangladesh": 2, "Bhutan": 365, "Burma": 963,
        "Burundi": 77, "Cameroon": 1, "Central African Republic": 14, "Chad": 1,
        "Colombia": 18, "Cuba": 18, "Dem. Rep. Congo": 448, "Ecuador": 1,
        "Eritrea": 73, "Ethiopia": 58, "Gambia": 1, "Guinea": 1, "Indonesia": 1,
        "Iran": 96, "Iraq": 263, "Jamaica": 1, "Korea, North": 1, "Nepal": 1,
        "Pakistan": 37, "Russia": 7, "Rwanda": 3, "Sierra Leone": 1,
        "Somalia": 259, "Sri Lanka (Ceylon)": 2, "Sudan": 69, "Syria": 53,
        "Uganda": 4, "Ukraine": 17, "Zimbabwe": 1,
    },
    2020: {
        "Burma": 128, "Dem. Rep. Congo": 94, "Ukraine": 38, "Afghanistan": 21,
        "El Salvador": 14, "Guatemala": 13, "Ethiopia": 12, "Sudan": 10,
        "Eritrea": 9, "Syria": 9,
    },
    2021: {
        "Afghanistan": 19, "Burma": 41, "Colombia": 2, "Dem. Rep. Con..": 180,
        "El Salvador": 16, "Eritrea": 22, "Ethiopia": 1, "Guatemala": 3,
        "Honduras": 3, "Iran": 13, "Kazakhstan": 1, "Liberia": 1, "Moldova": 8,
        "Pakistan": 5, "Republic of Sou..": 12, "Rwanda": 8, "Somalia": 3,
        "Sri Lanka (Ceyl..": 1, "Sudan": 5, "Syria": 37, "Ukraine": 4,
    },
    2022: {
        "Afghanistan": 44, "Bhutan": 4, "Burma": 127, "Burundi": 5,
        "Cambodia": 5, "Central African..": 26, "Dem. Rep. Con..": 212,
        "Egypt": 1, "El Salvador": 5, "Eritrea": 32, "Ethiopia": 13,
        "Guatemala": 53, "Honduras": 17, "Iran": 17, "Iraq": 1, "Moldova": 4,
        "Republic of Sou..": 6, "Somalia": 10, "Sri Lanka (Ceyl..": 3,
        "Sudan": 38, "Syria": 155, "Uganda": 7, "Ukraine": 21, "Venezuela": 12,
    },
    2023: {
        "Dem. Rep. Con..": 597, "Syria": 391, "Burma": 382, "Afghanistan": 214,
        "Sudan": 97, "Guatemala": 80, "Venezuela": 52, "Iran": 46,
        "Central African..": 44, "Moldova": 41, "Somalia": 39, "Pakistan": 38,
        "Colombia": 32, "Eritrea": 31, "El Salvador": 22,
        "Republic of Sou..": 21, "Ethiopia": 17, "Honduras": 13, "Belarus": 11,
        "Nicaragua": 11, "Burundi": 10, "Ukraine": 10, "Senegal": 7,
        "Yemen": 6, "Iraq": 5, "Haiti": 2, "Rwanda": 2, "Cameroon": 1,
        "China": 1, "Cuba": 1, "Mali": 1, "Nepal": 1, "Niger": 1,
    },
    2024: {
        "Afghanistan": 381, "Burma": 462, "Burundi": 10, "Cameroon": 6,
        "Central African Republic": 60, "Chad": 1, "Colombia": 13, "Congo": 17,
        "Cuba": 3, "Dem. Rep. Congo": 531, "Egypt": 1, "El Salvador": 36,
        "Eritrea": 122, "Ethiopia": 29, "Guatemala": 157, "Guinea": 9,
        "Haiti": 15, "Honduras": 44, "Iran": 14, "Iraq": 19, "Ivory Coast": 2,
        "Jamaica": 1, "Mali": 5, "Moldova": 15, "Nepal": 1, "Nicaragua": 123,
        "Niger": 1, "Pakistan": 25, "Palestine": 2,
        "Republic of South Sudan": 47, "Rwanda": 1, "Senegal": 9,
        "Somalia": 148, "Sri Lanka (Ceylon)": 1, "Sudan": 93, "Syria": 287,
        "The Gambia": 2, "Uganda": 1, "Ukraine": 3, "Venezuela": 512,
        "Vietnam": 1, "Yemen": 17,
    },
    2025: {
        "Burma": 204, "Venezuela": 191, "Afghanistan": 184,
        "Dem. Rep. Congo": 173, "Syria": 135, "Nicaragua": 98, "Somalia": 74,
        "Central African Republic": 50, "Guatemala": 48, "Eritrea": 43,
        "Republic of South Sudan": 33, "Ethiopia": 32, "Sudan": 31,
        "Burundi": 18, "Honduras": 18, "Rwanda": 16, "Belarus": 14,
        "Ukraine": 12, "Colombia": 11, "El Salvador": 10, "South Africa": 10,
        "Iraq": 9, "Iran": 8, "Pakistan": 5, "Cuba": 4, "Kyrgyzstan": 4,
        "Congo": 2, "Haiti": 2, "Egypt": 1, "Senegal": 1, "Yemen": 1,
    },
    2026: {"South Africa": 286},
}
# fmt: on
# Fiscal years whose report is a year-to-date report, with the pinned period
# end. A partial report for any other year, or a new as-of date, stops the
# run until it has been read against the source.
EXPECTED_PARTIAL_YEARS: dict[int, date] = {2026: date(2026, 8, 31)}

# =============================================================================
# 4. Gold schema
# =============================================================================

KEY_METRIC = "num_arrivals"
METRIC_COLUMNS = [KEY_METRIC]
STANDARD_COLUMNS = ["year", "county_fips", "nationality", KEY_METRIC, "detail_level"]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "nationality": pl.Utf8,
    KEY_METRIC: pl.Int64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "nationality"]
TIE_BREAK = "_report_as_of"  # YYYYMMDD of the report's period end

# =============================================================================
# 5. Per-file extraction
# =============================================================================


def read_report(path: Path, manifest: TransformManifest) -> ex.Report:
    """Route one bronze file to its reader; reconcile it; record provenance."""
    if path.suffix.lower() in (".xls", ".xlsx"):
        report, loss = ex.read_excel_report(path)
        manifest.record_read_loss(
            report.fiscal_year, path.name, loss["raw_rows"], loss["parsed_rows"]
        )
    else:
        # Text layer first; FY2022 (page images) and FY2024 (Type 3 fonts with
        # no Unicode map) have none and are read by OCR instead.
        report = ex.read_text_pdf(path) or ex.read_ocr_pdf(
            path, ex.ocr_cache_root(OCR_CACHE_DEFAULT), TARGET_STATE
        )

    fy = FILENAME_FY_RE.match(path.name)
    if fy and int(fy.group(1)) != report.fiscal_year:
        raise ValueError(
            f"{path.name}: filename FY{fy.group(1)}, title FY{report.fiscal_year}"
        )
    # Complete reports (spreadsheets, text layers) must reconcile nationally;
    # an OCR report is read only up to Georgia's block, so only its national
    # row and Georgia's rows are checked (below and in georgia_rows()).
    recon = ex.check_reconciliation(report) if report.complete else None
    national = [r for r in report.rows if r.kind == "national"]
    if report.route == "ocr" and (
        len(national) != 1 or national[0].status == "doubtful"
    ):
        raise ValueError(f"{path.name}: national total row not read cleanly")
    national_total = national[0].total
    if national_total != EXPECTED_NATIONAL_TOTALS.get(report.fiscal_year):
        raise ValueError(
            f"{path.name}: national total {national_total}, expected "
            f"{EXPECTED_NATIONAL_TOTALS.get(report.fiscal_year)}"
        )

    manifest.record_file(
        path, report.fiscal_year, report.era, len(report.rows), report.header
    )
    manifest.notes.setdefault("extraction", {})[path.name] = _extraction_note(
        report, recon, national_total
    )
    logger.info(
        "%s: %s (%s), FY%d %s..%s, %d rows read, national total %s",
        path.name,
        report.era,
        report.route,
        report.fiscal_year,
        report.period_start,
        report.period_end,
        len(report.rows),
        f"{national_total:,}",
    )
    return report


def _extraction_note(report: ex.Report, recon: dict | None, national: int) -> dict:
    """Per-file extraction ledger for the manifest (the data review reads it)."""
    stats = {k: v for k, v in report.stats.items() if k != "ocr"}
    note = {
        "era": report.era,
        "route": report.route,
        "fiscal_year": report.fiscal_year,
        "period": f"{report.period_start} .. {report.period_end}",
        "partial_year": report.is_partial_year,
        "data_as_of_footer": report.data_as_of,
        "column_header": report.header,
        "month_columns": report.month_columns,
        "rows_read": len(report.rows),
        "national_total": national,
        **stats,
    }
    if report.page_count is not None:
        note["pages_read"] = f"{len(report.pages_read)} of {report.page_count}"
    if recon is not None:
        note["reconciliation"] = recon
    if "ocr" in report.stats:
        note["ocr"] = report.stats["ocr"]
    return note


def select_reports(
    reports: list[ex.Report], manifest: TransformManifest
) -> list[ex.Report]:
    """One report per fiscal year: the latest period end (then data pull) wins.

    RPC's reports are cumulative within a fiscal year and later ones reconcile
    earlier months, so a year-end report supersedes a year-to-date one. Done
    explicitly, before the collision guard, because two reports of one year
    are two real readings, not a duplicate. Today a no-op.
    """
    by_year: dict[int, list[ex.Report]] = {}
    for report in reports:
        by_year.setdefault(report.fiscal_year, []).append(report)
    kept, superseded = [], []
    for year, group in sorted(by_year.items()):
        group.sort(
            key=lambda r: (r.period_end, ex.parse_data_as_of(r.data_as_of) or "")
        )
        kept.append(group[-1])
        for old in group[:-1]:
            reason = f"FY{year}: {old.path.name} superseded by {group[-1].path.name}"
            manifest.record_filtered(year, len(old.rows), reason)
            superseded.append(reason)
            logger.info(reason)
    manifest.add_note("superseded_reports", superseded)
    return kept


def assert_expected_periods(reports: list[ex.Report]) -> None:
    """Full years end on September 30; a year-to-date report is pinned.

    A new year-to-date report (a later as-of date) or a year-end report for a
    pinned partial year stops the run until the pins are updated from a read
    of the source.
    """
    for r in reports:
        expected_end = EXPECTED_PARTIAL_YEARS.get(
            r.fiscal_year, date(r.fiscal_year, 9, 30)
        )
        if r.period_end != expected_end:
            raise ValueError(
                f"{r.path.name}: FY{r.fiscal_year} period {r.period_start}.."
                f"{r.period_end}, expected to end {expected_end}"
            )


# =============================================================================
# 6. Georgia's rows
# =============================================================================


def georgia_rows(report: ex.Report, manifest: TransformManifest) -> pl.DataFrame:
    """Georgia's printed rows of one report: raw label, count, read status.

    Columns: year, label_raw, kind (state_total | nationality), num (NULL for
    a doubtful OCR row), _report_as_of.
    """
    rows = [r for r in report.rows if r.state == TARGET_STATE]
    totals = [r for r in rows if r.kind == "state_total"]
    has_state_totals = any(r.kind == "state_total" for r in report.rows)
    if len(totals) != (1 if has_state_totals else 0) or not rows:
        raise ValueError(f"{report.path.name}: {len(totals)} Georgia total rows")
    if any(r.status == "doubtful" for r in totals):
        raise ValueError(f"{report.path.name}: Georgia's total row is unreadable")
    df = pl.DataFrame(
        {
            "label_raw": [r.nationality for r in rows],
            "kind": [r.kind for r in rows],
            "num": [None if r.status == "doubtful" else r.total for r in rows],
        },
        schema={"label_raw": pl.Utf8, "kind": pl.Utf8, "num": pl.Int64},
    ).with_columns(
        pl.lit(report.fiscal_year, dtype=pl.Int32).alias("year"),
        pl.lit(int(report.period_end.strftime("%Y%m%d")), dtype=pl.Int64).alias(
            TIE_BREAK
        ),
    )
    # Bronze rows = every printed row read from the file; all but Georgia's
    # are filtered here (OCR reports are read only through Georgia's block).
    manifest.record_bronze(report.fiscal_year, len(report.rows))
    others = len(report.rows) - df.height
    manifest.record_filtered(
        report.fiscal_year,
        others,
        "rows of other states and the national total (Georgia only)",
    )
    if report.route == "ocr":
        _record_ocr_outcomes(report, rows, manifest)
    return df


def _record_ocr_outcomes(
    report: ex.Report, rows: list[ex.Row], manifest: TransformManifest
) -> None:
    """Per-file OCR reconciliation ledger: rows re-read, rows left doubtful."""
    outcome = {
        "georgia_rows_read": len(rows),
        "reconciled_as_read": sum(r.status == "read" for r in rows),
        "reconciled_after_reread": [
            {
                "nationality_as_printed": r.nationality,
                "damaged_tokens": r.reread["damaged"],
                "missing_total": ex.TOTAL not in r.reread["primary"],
                "reread_values": {
                    c: r.values[c]
                    for c in {*r.reread["damaged"], ex.TOTAL}
                    if c in r.values
                },
                "reconciling_readings": r.reread["reconciling_readings"],
            }
            for r in rows
            if r.status == "reread"
        ],
        "doubtful_rows_nulled": [r.nationality for r in rows if r.status == "doubtful"],
    }
    manifest.notes.setdefault("ocr_reconciliation", {})[report.path.name] = outcome
    logger.info(
        "%s: Georgia OCR rows - %d as read, %d re-read, %d doubtful",
        report.path.name,
        outcome["reconciled_as_read"],
        len(outcome["reconciled_after_reread"]),
        len(outcome["doubtful_rows_nulled"]),
    )


def assert_expected_rows(source: pl.DataFrame) -> None:
    """Georgia's printed nationality rows against the doc's counts and values."""
    problems = []
    nat = source.filter(pl.col("kind") == "nationality")
    counts = dict(nat.group_by("year").len().iter_rows())
    for year in sorted(set(counts) | set(EXPECTED_NATIONALITY_COUNTS)):
        if counts.get(year) != EXPECTED_NATIONALITY_COUNTS.get(year):
            problems.append(
                f"FY{year}: {counts.get(year)} Georgia nationality rows, expected "
                f"{EXPECTED_NATIONALITY_COUNTS.get(year)}"
            )
    printed = {
        (y, label): n for y, label, n in nat.select("year", "label_raw", "num").rows()
    }
    for year, values in EXPECTED_NATIONALITY_VALUES.items():
        for label, expected in values.items():
            if printed.get((year, label)) != expected:
                problems.append(
                    f"FY{year} {label!r}: read {printed.get((year, label))}, "
                    f"expected {expected}"
                )
    if problems:
        raise ValueError(
            "Georgia rows differ from the expected values:\n  " + "\n  ".join(problems)
        )
    logger.info(
        "Georgia nationality rows match the expected counts (%d years) and %d "
        "pinned values",
        len(counts),
        sum(len(v) for v in EXPECTED_NATIONALITY_VALUES.values()),
    )


# =============================================================================
# 7. Georgia's rows -> the gold grid
# =============================================================================


def check_label_variants() -> None:
    """Each truncated label must be a prefix of the label it resolves to."""
    for variant, full in LABEL_VARIANTS.items():
        if full not in NATIONALITY_TOKENS:
            raise ValueError(f"{variant!r} resolves to unknown label {full!r}")
        stem = variant.removesuffix("..")
        if variant.endswith("..") and not full.startswith(stem):
            raise ValueError(f"{variant!r} is not a truncation of {full!r}")


def map_nationalities(
    source: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """Printed label -> token through the explicit map (unseen label -> NULL).

    An unseen label is left NULL and recorded as unmapped, so the manifest
    write stops the run (fail-closed); it is also raised here, clearly.
    """
    mapped = source.with_columns(
        pl.col("label_raw")
        .replace_strict(RAW_LABEL_MAP, default=None)
        .alias("nationality")
    )
    manifest.record_categorical(
        "nationality", RAW_LABEL_MAP, mapped["label_raw"], mapped["nationality"]
    )
    unseen = mapped.filter(pl.col("nationality").is_null())
    if unseen.height:
        pairs = sorted(set(unseen.select("year", "label_raw").rows()))
        raise ValueError(f"Unseen nationality labels (year, printed): {pairs}")
    dup = mapped.group_by("year", "nationality").len().filter(pl.col("len") > 1)
    if dup.height:
        raise ValueError(f"Two printed labels map to one token in a year:\n{dup}")
    return mapped


def georgia_totals(mapped: pl.DataFrame) -> pl.DataFrame:
    """The `all` row per year: the state total row, or the rows' sum (FY2025).

    Checks every year that the nationality rows sum to the total (or, where
    a doubtful row was NULLed, stay at or below it).
    """
    per_year = mapped.group_by("year").agg(
        pl.col("num").filter(pl.col("kind") == "state_total").first().alias("printed"),
        (pl.col("kind") == "state_total").sum().alias("n_total_rows"),
        pl.col("num").filter(pl.col("kind") == "nationality").sum().alias("rows_sum"),
        (pl.col("num").is_null() & (pl.col("kind") == "nationality"))
        .sum()
        .alias("doubtful"),
        pl.col(TIE_BREAK).first(),
    )
    no_total = pl.col("n_total_rows") == 0
    doubtful = pl.col("doubtful") > 0
    residual = pl.col("printed") != pl.col("rows_sum")
    bad = per_year.filter(
        (no_total & doubtful)
        | (~doubtful & pl.col("printed").is_not_null() & residual)
        | (doubtful & (pl.col("rows_sum") > pl.col("printed")))
    )
    if bad.height:
        raise ValueError(f"Georgia's rows do not reconcile to its total:\n{bad}")
    return per_year.with_columns(
        pl.coalesce("printed", "rows_sum").alias(KEY_METRIC),
        pl.when(pl.col("n_total_rows") > 0)
        .then(pl.lit("state Total row"))
        .otherwise(pl.lit("sum of Georgia's nationality rows (no state total row)"))
        .alias("source"),
    )


def assert_expected_totals(totals: pl.DataFrame) -> None:
    got = dict(totals.select("year", KEY_METRIC).rows())
    if got != EXPECTED_GEORGIA_TOTALS:
        diff = {
            y: (got.get(y), EXPECTED_GEORGIA_TOTALS.get(y))
            for y in sorted(set(got) | set(EXPECTED_GEORGIA_TOTALS))
            if got.get(y) != EXPECTED_GEORGIA_TOTALS.get(y)
        }
        raise ValueError(f"Georgia totals (read, expected) differ: {diff}")
    logger.info(
        "Georgia totals match the expected series for all %d fiscal years", len(got)
    )


def build_grid(mapped: pl.DataFrame, totals: pl.DataFrame) -> pl.DataFrame:
    """Every vocabulary value x every year, 0 where RPC lists no row.

    The vocabulary is every token seen in any Georgia row. A doubtful OCR row
    stays NULL (it was printed, so it is not a zero).
    """
    cells = mapped.filter(pl.col("kind") == "nationality").select(
        "year",
        "nationality",
        pl.col("num").alias(KEY_METRIC),
        pl.lit(True).alias("_printed"),
    )
    vocab = pl.DataFrame(
        {"nationality": sorted(cells["nationality"].unique().to_list())}
    )
    years = totals.select("year", TIE_BREAK)
    grid = (
        years.join(vocab, how="cross")
        .join(cells, on=["year", "nationality"], how="left")
        .with_columns(
            pl.when(pl.col("_printed").is_null())
            .then(pl.lit(0, dtype=pl.Int64))
            .otherwise(pl.col(KEY_METRIC))
            .alias(KEY_METRIC)
        )
    )
    all_rows = totals.select(
        "year", TIE_BREAK, pl.lit(ALL).alias("nationality"), KEY_METRIC
    )
    cols = ["year", "nationality", KEY_METRIC, TIE_BREAK]
    return pl.concat([all_rows.select(cols), grid.select(cols)]).with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )


def record_grid_notes(
    mapped: pl.DataFrame,
    totals: pl.DataFrame,
    gold: pl.DataFrame,
    manifest: TransformManifest,
) -> None:
    """Manifest notes on the Georgia totals, vocabulary, zero-fill and deferrals."""
    vocab = sorted(set(gold["nationality"].to_list()) - {ALL})
    zero = gold.filter((pl.col("nationality") != ALL) & (pl.col(KEY_METRIC) == 0))
    manifest.add_note(
        "georgia_totals",
        {
            str(y): {"all": n, "source": s}
            for y, n, s in totals.sort("year")
            .select("year", KEY_METRIC, "source")
            .rows()
        },
    )
    manifest.add_note("nationality_vocabulary", {"values": len(vocab), "tokens": vocab})
    manifest.add_note(
        "nationality_label_variants",
        {
            "variants_resolved": LABEL_VARIANTS,
            "observed": sorted(
                set(mapped["label_raw"].to_list()) & set(LABEL_VARIANTS)
            ),
            "never_in_a_georgia_row": {
                "Gaza Strip": "RPC's separate label; Georgia rows print Palestine",
                "Georgia": "the country (georgia_country); only other states' rows",
                "Burkina Faso (..": "FY2021-FY2023 truncation; no Georgia arrivals",
            },
        },
    )
    manifest.add_note(
        "zero_filled_cells_by_year",
        {str(y): n for y, n in zero.group_by("year").len().sort("year").rows()},
    )
    manifest.add_note(
        "null_cells",
        gold.filter(pl.col(KEY_METRIC).is_null()).select("year", "nationality").rows(),
    )
    manifest.add_note(
        "row_flow",
        (
            "bronze rows = every printed row read from a report (all states for "
            "spreadsheets and text-layer PDFs; for the OCR'd FY2022/FY2024 reports "
            "only the national row and Georgia's block, the pages read). Rows of "
            "other states and the national row are filtered. Gold per year = the "
            f"`all` row + {len(vocab)} nationality cells: Georgia's printed rows "
            "plus zero-filled cells for vocabulary nationalities absent that year."
        ),
    )
    manifest.add_note(
        "deferred",
        {
            "month_grain": (
                "FY2021+ reports print arrivals by fiscal month (Oct-Sep; FY2026 "
                "omits months with no arrivals nationally). The same measure at a "
                "finer grain; read and used to verify every row, not published "
                "here (this topic's year is the fiscal year). The sibling topic "
                "refugee_arrivals_monthly publishes them by calendar month."
            )
        },
    )


# =============================================================================
# 8. Contract
# =============================================================================


def _expected_totals_check() -> dict:
    """Georgia's `all` rows = RPC's published totals, for exactly those years."""
    expected = ", ".join(f"({y}, {n})" for y, n in EXPECTED_GEORGIA_TOTALS.items())
    return {
        "name": "georgia_totals_match_rpc",
        "description": (
            "Georgia's 'all' row equals the total RPC published for each "
            "fiscal year (FY2012-FY2025 year-end, FY2026 year-to-date), and "
            "no other fiscal year is present."
        ),
        "dimension": "accuracy",
        "query": (
            "SELECT COUNT(*) FROM (SELECT e.year AS ey, g.year AS gy, e.n AS en, "
            f"g.{KEY_METRIC} AS gn FROM (VALUES {expected}) AS e(year, n) "
            "FULL OUTER JOIN (SELECT year, "
            f"{KEY_METRIC} FROM {{object}} WHERE nationality = 'all') AS g "
            "ON e.year = g.year) WHERE ey IS NULL OR gy IS NULL OR en <> gn"
        ),
        "mustBe": 0,
    }


def quality_checks(null_cells: list[tuple[int, str]]) -> list[dict]:
    allowed_nulls = " OR ".join(
        f"(year = {y} AND nationality = '{n}')" for y, n in null_cells
    )
    return [
        {
            "name": "all_equals_sum_of_nationalities",
            "description": (
                "Per fiscal year, the nationality = 'all' row equals the sum of the "
                "nationality rows exactly (a NULLed doubtful row may only leave the "
                "parts below the total). Nationalities partition Georgia's arrivals."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, "
                f"MAX(CASE WHEN nationality = 'all' THEN {KEY_METRIC} END) AS total, "
                f"SUM(CASE WHEN nationality <> 'all' THEN {KEY_METRIC} END) AS parts, "
                f"SUM(CASE WHEN nationality <> 'all' AND {KEY_METRIC} IS NULL "
                "THEN 1 ELSE 0 END) AS nulls FROM {object} GROUP BY year) "
                "WHERE total IS NULL OR (nulls = 0 AND parts <> total) "
                "OR (nulls > 0 AND parts > total)"
            ),
            "mustBe": 0,
        },
        {
            "name": "complete_grid_every_year",
            "description": (
                "Structural: every fiscal year carries one 'all' row and one row "
                "for every nationality in the vocabulary (zero-filled)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(*) AS n, "
                "SUM(CASE WHEN nationality = 'all' THEN 1 ELSE 0 END) AS totals "
                "FROM {object} GROUP BY year) "
                "WHERE n <> (SELECT COUNT(DISTINCT nationality) FROM {object}) "
                "OR totals <> 1"
            ),
            "mustBe": 0,
        },
        {
            "name": "state_rows_only",
            "description": (
                "Structural: county_fips is NULL on every row - RPC reports "
                "arrivals by state, with no county or city."
            ),
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": "no_null_outside_doubtful_cells",
            "description": (
                "RPC publishes every count, so a NULL is only an OCR row that "
                "could not be read with certainty (recorded on the manifest); "
                f"there are {len(null_cells)}. The 'all' row is never NULL."
            ),
            "dimension": "completeness",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NULL"
                + (f" AND NOT ({allowed_nulls})" if null_cells else "")
            ),
            "mustBe": 0,
        },
        _expected_totals_check(),
    ]


def _partial_year_text(reports: list[ex.Report]) -> str:
    """'FY2026 covers 2025-10-01 through 2026-08-31 only' for each YTD report."""
    return "; ".join(
        f"FY{r.fiscal_year} covers {r.period_start} through {r.period_end} only"
        for r in reports
        if r.is_partial_year
    )


def _partial_report_text(reports: list[ex.Report]) -> str:
    """'FY2026 fiscal-year-to-date report (2025-10-01 through 2026-08-31)'."""
    return " and ".join(
        f"FY{r.fiscal_year} fiscal-year-to-date report ({r.period_start} through "
        f"{r.period_end})"
        for r in reports
        if r.is_partial_year
    )


def _data_pull_text(reports: list[ex.Report]) -> str:
    return "; ".join(
        f"FY{r.fiscal_year} {r.data_as_of}" for r in reports if r.data_as_of
    )


def build_limitations(reports: list[ex.Report], vocab_size: int, ocr: dict) -> str:
    partial = _partial_year_text(reports)
    reread = sum(len(v["reconciled_after_reread"]) for v in ocr.values())
    doubtful = sum(len(v["doubtful_rows_nulled"]) for v in ocr.values())
    return " ".join(
        [
            "year is the FEDERAL FISCAL YEAR (October 1 - September 30), the reverse "
            "of this domain's calendar-year enforcement topics: FY2024 runs from "
            "2023-10-01 to 2024-09-30. Figures match RPC's published reports.",
            f"PARTIAL YEAR: {partial} (fiscal year to date). RPC's "
            "fiscal-year-to-date report is replaced by "
            "the year-end report once published; never compare it with a full year.",
            "The state concept changes: FY2012-FY2020 reports count arrivals by "
            "Placement State, FY2021-FY2023 by Affiliate State (the state of the "
            "resettlement agency affiliate), and FY2024 onward by Actual Destination "
            "State, which RPC defines as the placement state for Virtual R&P cases "
            "and the affiliate state for all other cases. For conventionally placed "
            "refugees the three coincide, and the series is published as one.",
            "Refugees only: Special Immigrant Visa (SIV) recipients who receive "
            "resettlement (R&P) benefits are excluded from every report, so the "
            "Afghans counted here are refugees, not SIV holders; Amerasian/SIV "
            "arrivals are a separate RPC report.",
            "RPC notes that historical monthly arrivals are subject to change due to "
            "reconciliation, so a re-issued report can differ from an earlier one; "
            "the FY2024 report is RPC's `_updated` re-issue (as of 30 Oct 2024). "
            "Data-pull timestamps printed on the PDF reports: "
            f"{_data_pull_text(reports)}; the FY2012-FY2020 spreadsheets print none.",
            "From FY2020 RPC notes that, under the settlement in Doe et al. v. Trump "
            "(W.D. Wash.), certain arrivals count toward the FY2018 admissions "
            "ceiling: this affects which ceiling an arrival counts against, not the "
            "arrival counts.",
            f"nationality holds {vocab_size} nationalities "
            "(every one with a Georgia arrival in some year) plus 'all' = Georgia's "
            f"total ({vocab_size + 1} values). The {NATIONALITY_BASIS} "
            "FY2021-FY2023 truncated labels "
            "and 'Gambia'/'The Gambia' are unified; congo is the Republic of the "
            "Congo, distinct from dem_rep_congo; sudan is distinct from "
            "republic_of_south_sudan; burma is RPC's name for Myanmar. FY2025's "
            "report prints no state totals, so its 'all' row is the sum of "
            "Georgia's nationality rows.",
            "A 0 is a real zero: RPC lists only nationalities with arrivals, and "
            "every year's rows reconcile to the total, so a nationality absent from "
            "a year had no Georgia arrivals. RPC publishes exact counts down to 1 "
            "with no suppression.",
            "Statewide only: the report has no county or city, so county_fips is "
            "always NULL. Annual only: the FY2021+ reports also give fiscal months, "
            "which are not published here.",
            "The FY2022 (page images) and FY2024 (fonts with no text mapping) "
            "reports were read by OCR. Every Georgia row was verified twice - its "
            "months sum to its total and the rows sum to Georgia's total - and "
            f"matches the published totals; {reread} rows needed a cell re-read "
            f"and {doubtful} could not be verified (NULL).",
        ]
    )


def contract_columns(reports: list[ex.Report], vocab: list[str]) -> list[dict]:
    partial = _partial_year_text(reports)
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2024,
            "short_description": "Federal fiscal year (Oct 1 - Sep 30).",
            "description": (
                "Federal fiscal year of arrival (October 1 - September 30): FY N "
                "runs from October 1 of calendar year N-1, so 2024 = 2023-10-01 to "
                f"2024-09-30. Year to date: {partial}, not a full year."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": None,
            "description": (
                "Always NULL: RPC reports arrivals by state only. Kept for the "
                "immigration domain's shared key shape."
            ),
        },
        {
            "name": "nationality",
            "type": "string",
            "nullable": False,
            "validValues": [ALL, *vocab],
            "example": "afghanistan",
            "short_description": "Refugee's nationality ('all' = Georgia total).",
            "description": (
                "The nationality RPC classifies each arrival by: the principal "
                "(primary) applicant's nationality, which RPC applies to every "
                "family member on the case (see limitations), in "
                "a topic vocabulary covering every nationality with at least one "
                "Georgia arrival in any fiscal year; 'all' = every arrival in "
                "Georgia. congo is the Republic of the Congo and dem_rep_congo the "
                "Democratic Republic of the Congo; sudan and "
                "republic_of_south_sudan are distinct; burma is Myanmar; "
                "sri_lanka is RPC's 'Sri Lanka (Ceylon)'. The nationality rows "
                "partition the 'all' row."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": 3227,
            "label": "Refugee Arrivals",
            "short_description": "Refugees resettled in Georgia in the fiscal year.",
            "null_meaning": (
                "an OCR'd report row that could not be verified (none in this "
                "release); the 'all' row is never NULL"
            ),
            "description": (
                "Refugees who arrived in the United States in the fiscal year and "
                "were resettled in Georgia (placement state through FY2020, "
                "affiliate state FY2021-FY2023, actual destination state from "
                "FY2024), from RPC's Refugee Arrivals by State and Nationality "
                "reports. Excludes Special Immigrant Visa recipients. A 0 is a "
                f"real zero. Year to date: {partial}."
            ),
        },
    ]


def _example_queries(latest_full: int) -> list[dict]:
    return [
        {
            "description": "Georgia's refugee arrivals by federal fiscal year",
            "query": (
                f"SELECT year, {KEY_METRIC} FROM {TOPIC} WHERE nationality = 'all' "
                "ORDER BY year"
            ),
        },
        {
            "description": f"Nationalities of Georgia's FY{latest_full} arrivals",
            "query": (
                f"SELECT nationality, {KEY_METRIC} FROM {TOPIC} WHERE year = "
                f"{latest_full} AND nationality <> 'all' AND {KEY_METRIC} > 0 "
                f"ORDER BY {KEY_METRIC} DESC"
            ),
        },
        {
            "description": "Afghan refugee arrivals in Georgia over time",
            "query": (
                f"SELECT year, {KEY_METRIC} FROM {TOPIC} WHERE nationality = "
                "'afghanistan' ORDER BY year"
            ),
        },
    ]


def write_contract(
    reports: list[ex.Report], gold: pl.DataFrame, manifest: TransformManifest
) -> None:
    vocab = sorted(set(gold["nationality"].to_list()) - {ALL})
    null_cells = (
        gold.filter(pl.col(KEY_METRIC).is_null()).select("year", "nationality").rows()
    )
    years = [r.fiscal_year for r in reports]
    latest_full = max(r.fiscal_year for r in reports if not r.is_partial_year)
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        title="Refugee Arrivals in Georgia by Nationality",
        summary=(
            "Refugees resettled in Georgia each federal fiscal year since FY2012, "
            "by nationality, from the State Department's arrival reports."
        ),
        description=(
            "Refugees resettled in Georgia by nationality, per federal fiscal "
            "year, from the U.S. Department of State Refugee Processing Center's "
            "'Refugee Arrivals by State and Nationality' reports: the FY"
            f"{min(years)}-FY{latest_full} year-end reports and the "
            f"{_partial_report_text(reports)}. One row per fiscal year and "
            "nationality, plus Georgia's total (nationality = 'all')."
        ),
        columns=contract_columns(reports, vocab),
        source=(
            "U.S. Department of State, Bureau of Population, Refugees, and "
            "Migration, Refugee Processing Center - Refugee Arrivals by State and "
            "Nationality (fiscal-year reports); analyzed by Georgia Civic Data"
        ),
        source_url=SOURCE_URL,
        update_frequency="monthly",
        year_range=(min(years), max(years)),
        limitations=build_limitations(
            reports, len(vocab), manifest.notes.get("ocr_reconciliation", {})
        ),
        usage=(
            "Star-schema fact table of Georgia statewide rows (county_fips always "
            "NULL). Filter nationality = 'all' for Georgia's total per fiscal year; "
            "pin a year and exclude 'all' for the nationality breakdown - never sum "
            "'all' with the nationality rows. The latest fiscal year may be "
            "year-to-date. Read directly with DuckDB over Parquet."
        ),
        example_queries=_example_queries(latest_full),
        quality_checks=quality_checks(null_cells),
        # RPC suppresses nothing and the topic is exempt from the domain's
        # county small-cell rule (state rows only): every 0 is real.
        suppressed_to_null=False,
        zero_is_real=True,
        default_detail="states",
        search_aliases={
            "en": [
                "refugee resettlement",
                "resettled refugees",
                "refugee admissions",
                "newly arrived refugees",
                "refugee program",
                "humanitarian arrivals",
                "refugees per year",
                "refugees and migrants",
                "immigrants and refugees",
                "refugee immigration",
            ],
            "es": [
                "reasentamiento de refugiados",
                "refugiados reasentados",
                "admisión de refugiados",
                "refugiados recién llegados",
                "programa de refugiados",
                "llegadas humanitarias",
                "refugiados por año",
                "refugiados y migrantes",
                "inmigrantes y refugiados",
                "inmigración de refugiados",
            ],
        },
    )


# =============================================================================
# 9. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for tool in ("pdftoppm", "tesseract"):
        if shutil.which(tool) is None:
            raise RuntimeError(f"{tool} is required to read the OCR'd reports")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    check_label_variants()

    # 1. Read every report (each reconciled and checked against its national
    #    total), one report per fiscal year, then Georgia's printed rows.
    paths = list_bronze_files(BRONZE_DIR, extensions=BRONZE_EXTENSIONS)
    reports = select_reports([read_report(p, manifest) for p in paths], manifest)
    assert_expected_periods(reports)
    source = pl.concat([georgia_rows(r, manifest) for r in reports])
    assert_expected_rows(source)

    # 2. Labels -> vocabulary, Georgia totals (gated), the zero-filled grid.
    mapped = map_nationalities(source, manifest)
    totals = georgia_totals(mapped)
    assert_expected_totals(totals)
    gold = build_grid(mapped, totals)
    gold = harmonize_columns([gold], STANDARD_COLUMNS, TARGET_TYPES)[0]

    # 3. Collision guard, then dedup. Tie-break: the latest report of a fiscal
    #    year wins (highest period end), the rule select_reports() already
    #    applied at file level - so this safety net can only see identical rows.
    gold = null_aggregate_geography(
        gold, "detail_level", IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"]
    )
    assert_no_natural_key_collisions(gold, NATURAL_KEYS, METRIC_COLUMNS)
    gold = deduplicate_by_levels(
        gold, {"state": ["year", "nationality"]}, sort_col=TIE_BREAK
    ).drop(TIE_BREAK)
    # No §4b masks: every value is a non-negative count that reconciles.

    spikes = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning("NULL-rate spikes: %s", spikes.details)
    validate_output(
        gold, required_non_null=["year", "nationality", "detail_level"], log_only=False
    )

    # 4. Manifest stats on the final frame, export, manifest.
    record_grid_notes(mapped, totals, gold, manifest)
    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    export_to_parquet(
        gold,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    # 5. Contract.
    write_contract(reports, gold, manifest)

    # 6. ALWAYS LAST: validate the gold against the contract just emitted.
    run_topic_validation(GOLD_DIR)
    logger.info("%s transform complete: %d rows", TOPIC, gold.height)


if __name__ == "__main__":
    main()

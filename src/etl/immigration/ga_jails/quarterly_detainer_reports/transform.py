"""Transform the Georgia § 42-4-16 quarterly jail reports into gold.

Source: 323 quarterly reports that 91 of Georgia's 159 counties published on
their own websites under **O.C.G.A. § 42-4-16** (HB 1105, the Georgia Criminal
Alien Track and Report Act of 2024), collected by the sweep in
`src/etl/immigration/ga_jails/discovery/`. The statute makes a supervisor at
every county jail and municipal detention facility publish five counts each
quarter - inmates booked, inquiries to the DHS Law Enforcement Support Center
about foreign-born inmates, responses received, responses indicating an
inmate's unlawful presence, and **immigration detainers issued by ICE** - plus a sworn
affidavit of compliance. Gold carries § 42-4-16(a)(1)-(5) and nothing else.

Measure family (data-cleaning-standards §2a): **ONE**. The five counts are
stages of a single subset hierarchy over the same event, a booking screened
under § 42-4-14:

    booked ⊇ LESC inquiries ⊇ responses ⊇ responses indicating unlawful
           presence ⊇ detainers

`num_detainers` is the key metric - the terminal stage and the reason the
series exists. The four upstream counts are its denominators, not separate
measures: a jail that queries LESC on every booking will show more detainers
than one that queries almost none at identical population (Fulton ran 89
inquiries against 5,480 bookings in a quarter; Coffee ran 714 against 714), so
`num_detainers` alone is not comparable across counties.

Where the numbers come from
---------------------------
There are no bronze columns. Every figure was **read from the rendered page**
and is recorded, one row per (filing, reporting period), in `readings.csv`
beside this module - the transcription record, with the printed label of every
value, the period evidence, the non-statutory rows that were seen and
excluded, and a per-filing note. That file is the input to this transform.

It is a transcription rather than a parse because machine text cannot be
trusted here: 162 of the 296 PDFs are scans, four filings are photographs, and
even a PDF *with* a text layer is often an OCR layer (Chatham's reads `TotaI
Number of lnmates Booked`, Taylor's renders 141 as `L4L`). The bronze
structure doc's ETL consideration 2 names the dangerous failure - values
landing on a different line from their labels, which a parser pairs up
silently and wrongly.

`_extract.py` still parses every document, and this transform **cross-checks**
its parse against `readings.csv` field by field, reporting the agreement rate
on the manifest. Any disagreement on a machine-readable document (real text
layer, HTML, XLSX, DOCX) is a hard error: those parse reliably, so a mismatch
means one of the two readings is wrong and a human has to say which.

Decisions this transform makes, each recorded on the manifest
-------------------------------------------------------------
- **County grain, facilities summed.** Grain is `year` × `quarter` ×
  `county_fips`. Two municipal facilities file separately - East Point Police
  Department (Fulton) and Hartwell Municipal Jail (Hart) - and Fulton has both
  a county-sheriff and an East Point filing for 2025 Q3, so the county row is
  the deliberate sum of every § 42-4-16 filer in the county that quarter
  (disjoint populations; a person booked at East Point is not booked into the
  Fulton County Jail). `limitations` says so.
- **Only calendar quarters are published.** Seven filings report a month
  (Douglas' four jail-management-system printouts, Newton's three Q4 pages
  signed at each month's end) and one reports six months (Madison's Jul-Dec
  2024). A quarter cannot be reconstructed from them without assuming they
  partition it - Newton's Oct and Nov pages both print 336 bookings - so they
  are dropped, not summed.
- **Two misdated forms are overridden from their signature date**, the
  reconciliation the bronze structure doc's ETL consideration 3 requires.
- **Duplicate republications are collapsed after asserting they agree.**
- **The (a)(4) field is renamed at the input boundary.** `readings.csv` and
  `_extract.py` keep the field identifier they were transcribed under;
  `load_readings` maps it (value, printed-label and null-reason columns alike)
  to the canonical gold name `num_responses_unlawful_presence` before anything
  else reads it. Nothing downstream of that line sees the transcription name.
- **A value is published only under a label that means it.** Two §4b masks
  withhold a cell whose printed row counts something else: Hartwell's
  "criminal aliens booked" is not (a)(1), and a "Responses of Foreign-Born"
  or combined "Detainers / Confirmations" row is not (a)(4). The row and its
  other metrics survive; the masks are on the manifest.
- **Nothing else is smoothed.** About one county-quarter in nine publishes an
  impossible funnel (more detainers than responses, responses exceeding
  inquiries). Those are the jurisdictions' own published figures and are
  preserved verbatim (data-cleaning-standards §4b); the count is on the
  manifest, broken down by link, and two authored contract checks hold the
  one link that never breaks and bound the rest.

Disclosure control: this topic is **exempt** from the immigration domain's
county-cell rule, by name, in `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]
["exempt_topics"]`. That rule exists because ICE and EOIR hand the platform
raw person-level records with no upstream suppression. Here there is no
person-level bronze at all and the source *is* a published government
aggregate: the sheriff posted "3 detainers" on a public website because the
statute ordered them to. See the config comment for the full reasoning.

Usage:
    uv run python -m src.etl.immigration.ga_jails.quarterly_detainer_reports.transform
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.etl.immigration.ga_jails.quarterly_detainer_reports import _extract
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    IMMIGRATION_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import IMMIGRATION_DOMAIN_CONFIG, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "quarterly_detainer_reports"
BRONZE_DIR = Path("data/bronze/immigration/ga_jails/quarterly_detainer_reports")
GOLD_DIR = Path("data/gold/immigration/quarterly_detainer_reports")

# The verified transcription of every filing, checked in beside this module.
# See the module docstring for why it is an input rather than a parse.
READINGS = Path(__file__).parent / "readings.csv"

# Canonical gold name for § 42-4-16(a)(4). The transcription record and the
# document parser keep the field identifier they were built under
# (`_extract.FIELD_ILLEGAL`); it is renamed here, once, in `load_readings`, and
# every later step - masks, sums, manifest, contract - uses the gold name. The
# 2.0.0 contract (a breaking rename) carries no alias for the old name.
FIELD_UNLAWFUL_PRESENCE = "num_responses_unlawful_presence"

# Transcription/parser field identifier -> gold column, for every statutory
# field whose gold name differs. Applied to the value column and to its
# `_label` and `_null_reason` companions in `readings.csv`.
SOURCE_FIELD_RENAMES: dict[str, str] = {
    _extract.FIELD_ILLEGAL: FIELD_UNLAWFUL_PRESENCE,
}

# Gold metric columns, in statutory order, paired with the parser's key for the
# same field (used by the cross-check, which reads `_extract` output directly).
SOURCE_METRIC_FIELDS = list(_extract.STATUTORY_FIELDS)
METRIC_COLUMNS = [SOURCE_FIELD_RENAMES.get(f, f) for f in SOURCE_METRIC_FIELDS]

STANDARD_COLUMNS = [
    "year",
    "quarter",
    "county_fips",
    *METRIC_COLUMNS,
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "quarter": pl.Utf8,
    "county_fips": pl.Utf8,
    **{col: pl.Int64 for col in METRIC_COLUMNS},
    "detail_level": pl.Utf8,
}

NATURAL_KEYS = ["year", "quarter", "county_fips"]

# The quarter the filing reports, as the forms number it -> the gold token.
QUARTER_MAP: dict[str, str] = {str(n): f"q{n}" for n in (1, 2, 3, 4)}
QUARTER_VALUES = list(QUARTER_MAP.values())

# The corpus runs 2024 Q1 (Barrow, filed voluntarily before the section took
# effect on 2024-12-31) through 2026 Q2, the last quarter closed when the sweep
# ran on 2026-09-07. A filing claiming a later period has a defective form, not
# a completed quarter; PERIOD_OVERRIDES resolves the two that do.
COVERAGE_FIRST = (2024, 1)
COVERAGE_LAST = (2026, 2)

# =============================================================================
# 2. Per-filing decisions
#
# Every entry names the bronze file it applies to and the evidence behind it,
# so a reviewer can open that file and check. All of them land on the manifest.
# =============================================================================

# The reporting facility, where it is NOT the county sheriff's office. Used to
# keep two filers in one county from being read as duplicates of each other,
# and to say in the manifest which counties carry a municipal filing.
FACILITY_OVERRIDES: dict[str, str] = {
    # § 42-4-16 binds "a county jail or municipal detention facility". Two
    # municipal facilities file in their own right.
    "fulton_2025_q3_v2.pdf": "East Point Police Department",
    "hart_2026_q2.pdf": "Hartwell Municipal Jail",
}
COUNTY_SHERIFF = "county jail"

# (file, period_index) -> reason. Dropped rows are counted on the manifest by
# reason; none of them is a duplicate, so each is a real loss of coverage.
EXCLUDED_FILINGS: dict[tuple[str, int], str] = {
    # Douglas publishes a jail-management-system printout headed with an
    # explicit `[Date Entered] is between 'YYYY-MM-01' and 'YYYY-MM-31'` window
    # covering ONE MONTH, alongside the ordinary quarterly forms. The three
    # spring months sum exactly to the Q2 quarterly form it also filed
    # (inquiries 699+790+705 = 2,194; unlawful-presence responses 3+3+11 = 17;
    # detainers 0+0+3 = 3), which both confirms the readings and shows the
    # monthlies are components of a quarter already published, not quarters.
    ("douglas_2025_q2.pdf", 0): "monthly filing (March 2025), not a calendar quarter",
    (
        "douglas_2025_q2_v4.pdf",
        0,
    ): "monthly filing (April 2025), not a calendar quarter",
    ("douglas_2025_q2_v3.pdf", 0): "monthly filing (May 2025), not a calendar quarter",
    ("douglas_2025_q3.pdf", 0): "monthly filing (June 2025), not a calendar quarter",
    # Newton's 2025 bundle ends with three pages that all tick Quarter 4 but are
    # signed 31 October, 30 November and 31 December 2025, with bookings of
    # 336 / 336 / 347 against 999-1,133 in the county's real quarters. They are
    # monthly reports on a quarterly form. Summing them would assume they
    # partition Q4, and the identical 336 on two of them says they may not.
    ("newton_2025_q1.pdf", 3): "monthly filing (October 2025) on a Q4 form",
    ("newton_2025_q1.pdf", 4): "monthly filing (November 2025) on a Q4 form",
    ("newton_2025_q1.pdf", 5): "monthly filing (December 2025) on a Q4 form",
    # Madison's first filing states "This report period is from July 1, 2024
    # through December 31, 2024" - two quarters in one report, with no quarter
    # designation anywhere on the form. Its 644 bookings cannot be split.
    ("madison_2024_q4.pdf", 0): "six-month filing (2024 Q3+Q4), not a calendar quarter",
}

# (file, period_index) -> (year, quarter, evidence). The forms whose printed
# period contradicts itself, reconciled against the certification date, which
# is the evidence the bronze structure doc's ETL consideration 3 points to.
# `readings.csv` keeps what the form actually prints; this is the correction.
PERIOD_OVERRIDES: dict[tuple[str, int], tuple[int, int, str]] = {
    ("coffee_2026_q4.pdf", 0): (
        2024,
        4,
        "Form prints 'Calendar Year: 2026' with Quarter 4 ticked but is "
        "certified '001/06/2025' - 6 January 2025, six days after 2024 Q4 "
        "closed, when Georgia jails were signing their first reports. "
        "October-December 2026 had not happened when the sweep ran. Reading "
        "the year field as a typo needs one error; reading the certification "
        "date as a typo needs two. This is Coffee's only filing.",
    ),
    ("bartow_2025_q2.xlsx", 0): (
        2026,
        2,
        "Workbook still reads 'Calendar Year: 2025' with Quarter 2 ticked but "
        "its Date cell is 2026-07-01, the day after 2026 Q2 closed, which is "
        "when Bartow signs. 2025 Q2 is already filed by bartow_2025_q3.xlsx "
        "(April 1 - July 1 2025) with different figures, 1526/1526/216/140/12 "
        "against this workbook's 1504/1266/1226/98/26. Bartow's LESC response "
        "rate also runs 216 -> 565 -> 989 -> 992 across 2025 Q2 - 2026 Q1, "
        "which 1226 continues rather than starts. 2026 Q2 is otherwise "
        "Bartow's only missing quarter.",
    ),
}

# Filings whose (a)(1) row counts something other than § 42-4-16(a)(1). The
# value is NULLed rather than published under a label it does not match
# (data-cleaning-standards §4b: row preserved, cell masked, count logged).
NON_STATUTORY_BOOKED: dict[str, str] = {
    # Hartwell Municipal Jail's first row reads "Number of Criminal Aliens
    # Booked: 1" - a completely different denominator from total inmates
    # booked, and the trap the bronze structure doc's ETL consideration 14
    # names. Its form also has no (a)(3) row at all.
    "hart_2026_q2.pdf": (
        "form reports 'Criminal Aliens Booked', not total inmates booked"
    ),
}

# § 42-4-16(a)(4) asks for the responses that indicated an inmate's unlawful
# presence, as § 42-4-14 defines it. A filing whose (a)(4) row is labelled
# with no word of unlawful presence is counting something else and is NULLed
# under the same §4b rule as NON_STATUTORY_BOOKED - the row and its other four
# metrics survive.
#
# The live case is `Total # of Responses of Foreign-Born` (Clarke, Stephens,
# and East Point PD). Athens-Clarke's 2025 Q1 form prints, in full:
# 1,654 booked / 174 inquiries / 174 responses / **96 responses of
# foreign-born** / 11 detainers. 96 is the responses that concerned a
# foreign-born inmate, not the ones saying that inmate was unlawfully
# present - a foreign-born person can be lawfully present, and the 11
# detainers alongside it say so. Publishing 96 as (a)(4) would have Data Talk
# narrate "96 responses indicated unlawful presence in Clarke County" from a
# form that says nothing of the kind.
#
# Matched on the printed label rather than a file list, so a re-transcription
# cannot slip a new one through; UNLAWFUL_PRESENCE_LABEL_TOKENS is the
# allowlist and EXPECTED_AMBIGUOUS_UNLAWFUL_PRESENCE pins the count. The tokens
# are matched against the forms' own printed wording, which is why they
# include the source vocabulary.
UNLAWFUL_PRESENCE_LABEL_TOKENS = ("illegal", "unlawful", "undocumented", "confirm")
EXPECTED_AMBIGUOUS_UNLAWFUL_PRESENCE = 14

# A filing that prints ONE number under a label covering both (a)(4) and
# (a)(5) has not reported them separately. Barrow collapsed its "Confirmations"
# and "Detainers" bullets into a single `Detainers / Confirmations N` row from
# 2025 Q3; writing N into both columns would publish an inference as a reading
# and make the funnel's last link hold by construction. The number is a
# detainer count by its own first word, so (a)(5) keeps it and (a)(4) is
# NULLed. Detected by the two columns sharing a printed label.
EXPECTED_COMBINED_DETAINER_CONFIRMATION = 4

# =============================================================================
# 3. Reading the transcription record
# =============================================================================


def load_readings(manifest: TransformManifest) -> pl.DataFrame:
    """Load `readings.csv` and apply the per-filing decisions above."""
    if not READINGS.exists():
        raise FileNotFoundError(
            f"{READINGS} is missing - it is the transform's input, see the "
            "module docstring."
        )
    raw = pl.read_csv(READINGS, infer_schema_length=None)
    # Input boundary: transcription field identifiers -> gold column names.
    renames = {
        f"{source}{suffix}": f"{gold}{suffix}"
        for source, gold in SOURCE_FIELD_RENAMES.items()
        for suffix in ("", "_label", "_null_reason")
    }
    missing = sorted(set(renames) - set(raw.columns))
    if missing:
        raise ValueError(f"{READINGS.name} is missing expected columns: {missing}")
    clashing = sorted(set(renames.values()) & set(raw.columns))
    if clashing:
        raise ValueError(
            f"{READINGS.name} already carries gold column names {clashing}; "
            "the transcription interface must keep its own identifiers"
        )
    df = raw.rename(renames).with_columns(
        pl.col("county_fips").cast(pl.Utf8).str.zfill(5),
        pl.col("period_index").cast(pl.Int32),
        *[pl.col(col).cast(pl.Int64, strict=False) for col in METRIC_COLUMNS],
        pl.col("stated_year").cast(pl.Int32, strict=False),
        pl.col("stated_quarter").cast(pl.Int32, strict=False),
    )
    manifest.record_file(
        path=READINGS,
        year=0,  # the file spans every year; per-year counts are recorded below
        era="all",
        bronze_rows=raw.height,
        bronze_columns=raw.columns,
    )
    manifest.add_note(
        "source_field_renames",
        {
            "file": READINGS.name,
            "renamed_at_input": renames,
            "note": (
                "The transcription record and document parser keep the field "
                "identifiers they were built under; each is renamed to its gold "
                "column on load, before any mask or sum reads it."
            ),
        },
    )

    df = df.with_columns(
        pl.col("file")
        .replace_strict(FACILITY_OVERRIDES, default=COUNTY_SHERIFF)
        .alias("reporting_facility"),
        pl.col("stated_year").alias("year"),
        pl.col("stated_quarter").alias("quarter_num"),
    )

    # Bronze counts are taken HERE, before any row is dropped, so the
    # manifest's bronze -> gold arithmetic accounts for every exclusion below
    # rather than starting from an already-filtered frame. The period the row
    # is counted under is the one printed on the form; PERIOD_OVERRIDES moves
    # two rows between years afterwards, which `reclassified` records.
    for year, count in df.group_by("year").len().sort("year").iter_rows():
        manifest.record_bronze(year=int(year or 0), count=int(count))

    # --- period overrides ----------------------------------------------------
    for (name, period_index), (year, quarter, why) in PERIOD_OVERRIDES.items():
        hit = (pl.col("file") == name) & (pl.col("period_index") == period_index)
        if df.filter(hit).height != 1:
            raise ValueError(
                f"PERIOD_OVERRIDES: no unique row for {name}[{period_index}]"
            )
        before = df.filter(hit).select("stated_year", "stated_quarter").row(0)
        df = df.with_columns(
            pl.when(hit)
            .then(pl.lit(year, pl.Int32))
            .otherwise(pl.col("year"))
            .alias("year"),
            pl.when(hit)
            .then(pl.lit(quarter, pl.Int32))
            .otherwise(pl.col("quarter_num"))
            .alias("quarter_num"),
        )
        manifest.record_reclassified(
            year=year,
            count=1,
            reason=(
                f"{name}[{period_index}]: period reassigned from "
                f"{before[0]} Q{before[1]} as printed to {year} Q{quarter}. {why}"
            ),
        )

    # --- exclusions ----------------------------------------------------------
    for (name, period_index), reason in EXCLUDED_FILINGS.items():
        hit = (pl.col("file") == name) & (pl.col("period_index") == period_index)
        rows = df.filter(hit)
        if rows.height != 1:
            raise ValueError(
                f"EXCLUDED_FILINGS: no unique row for {name}[{period_index}]"
            )
        manifest.record_filtered(
            year=int(rows["year"][0] or 0),
            count=1,
            reason=f"{name}[{period_index}]: {reason}",
        )
        df = df.filter(~hit)

    # --- non-statutory (a)(1) cells -----------------------------------------
    # The transcription already leaves Hartwell's bookings cell empty (its
    # printed value went to `extra_fields`), so this is normally a no-op. It
    # is kept as an enforced guard rather than a comment: if a
    # re-transcription ever lets the "criminal aliens booked" figure through,
    # it is masked here, and either way the decision lands on the manifest.
    booked_guard: dict[str, dict] = {}
    for name, reason in NON_STATUTORY_BOOKED.items():
        hit = pl.col("file") == name
        rows = df.filter(hit)
        if not rows.height:
            raise ValueError(f"NON_STATUTORY_BOOKED: no row for {name}")
        masked = rows.filter(pl.col("num_inmates_booked").is_not_null()).height
        df = df.with_columns(
            pl.when(hit)
            .then(None)
            .otherwise(pl.col("num_inmates_booked"))
            .alias("num_inmates_booked")
        )
        # `record_masked` drops a zero-count event by design, so the guard's
        # outcome is noted either way - a reviewer should be able to see that
        # the rule ran and what it found, not just that nothing was masked.
        manifest.record_masked(
            column="num_inmates_booked", count=masked, reason=f"{name}: {reason}"
        )
        booked_guard[name] = {
            "reason": reason,
            "cells_masked_here": masked,
            "outcome": (
                "masked at transform time"
                if masked
                else "already empty in readings.csv (the printed value is "
                "recorded under extra_fields); guard held"
            ),
        }
    manifest.add_note("non_statutory_booked_guard", booked_guard)

    # --- (a)(4) rows whose printed label is not (a)(4) ------------------------
    col = FIELD_UNLAWFUL_PRESENCE
    col_label = f"{FIELD_UNLAWFUL_PRESENCE}_label"
    label = pl.col(col_label).str.to_lowercase()
    ambiguous = pl.col(col).is_not_null() & ~pl.any_horizontal(
        label.str.contains(token, literal=True)
        for token in UNLAWFUL_PRESENCE_LABEL_TOKENS
    )
    hits = df.filter(ambiguous)
    if hits.height != EXPECTED_AMBIGUOUS_UNLAWFUL_PRESENCE:
        raise ValueError(
            f"Expected {EXPECTED_AMBIGUOUS_UNLAWFUL_PRESENCE} (a)(4) readings with a "
            f"label that names no unlawful presence, found {hits.height}: "
            f"{sorted(set(hits[col_label]))}"
        )
    for printed, group in hits.group_by(col_label):
        manifest.record_masked(
            column=col,
            count=group.height,
            years=sorted({int(y) for y in group["year"] if y is not None}),
            reason=(
                f"printed label {printed[0]!r} counts responses about a "
                "foreign-born inmate, not the § 42-4-16(a)(4) subset that "
                "indicated unlawful presence "
                f"({', '.join(sorted(set(group['file'])))})"
            ),
        )
    df = df.with_columns(
        pl.when(ambiguous).then(None).otherwise(pl.col(col)).alias(col)
    )

    # --- one printed number covering both (a)(4) and (a)(5) -------------------
    combined = (
        pl.col(col).is_not_null()
        & (pl.col(col_label) == pl.col("num_detainers_label"))
        & (pl.col(col_label) != "")
    )
    hits = df.filter(combined)
    if hits.height != EXPECTED_COMBINED_DETAINER_CONFIRMATION:
        raise ValueError(
            f"Expected {EXPECTED_COMBINED_DETAINER_CONFIRMATION} filings printing "
            f"one number under a shared (a)(4)/(a)(5) label, found {hits.height}: "
            f"{sorted(set(hits['file']))}"
        )
    manifest.record_masked(
        column=col,
        count=hits.height,
        years=sorted({int(y) for y in hits["year"] if y is not None}),
        reason=(
            "the filing prints one number under a label covering both statutory "
            "fields ("
            + ", ".join(sorted(set(hits[col_label])))
            + "), so (a)(4) was not reported separately; the number is kept as "
            "the detainer count only (" + ", ".join(sorted(set(hits["file"]))) + ")"
        ),
    )
    df = df.with_columns(pl.when(combined).then(None).otherwise(pl.col(col)).alias(col))

    # --- unresolvable periods ------------------------------------------------
    unresolved = df.filter(pl.col("year").is_null() | pl.col("quarter_num").is_null())
    for row in unresolved.iter_rows(named=True):
        manifest.record_filtered(
            year=int(row["year"] or 0),
            count=1,
            reason=(
                f"{row['file']}[{row['period_index']}]: no calendar quarter could "
                "be resolved from the document"
            ),
        )
    df = df.drop_nulls(["year", "quarter_num"])

    # --- coverage window -----------------------------------------------------
    ordinal = pl.col("year") * 4 + pl.col("quarter_num")
    first = COVERAGE_FIRST[0] * 4 + COVERAGE_FIRST[1]
    last = COVERAGE_LAST[0] * 4 + COVERAGE_LAST[1]
    outside = df.filter((ordinal < first) | (ordinal > last))
    for row in outside.iter_rows(named=True):
        manifest.record_filtered(
            year=int(row["year"]),
            count=1,
            reason=(
                f"{row['file']}[{row['period_index']}]: period "
                f"{row['year']} Q{row['quarter_num']} is outside the collected "
                f"window {COVERAGE_FIRST[0]} Q{COVERAGE_FIRST[1]} - "
                f"{COVERAGE_LAST[0]} Q{COVERAGE_LAST[1]}"
            ),
        )
    df = df.filter((ordinal >= first) & (ordinal <= last))

    return df.with_columns(("q" + pl.col("quarter_num").cast(pl.Utf8)).alias("quarter"))


# =============================================================================
# 4. Cross-check: the document parser against the transcription
# =============================================================================

# Extraction methods whose text is exact rather than OCR'd. A parser/reading
# disagreement on one of these is a hard error - both readings claim to be
# reading the same unambiguous characters, so one of them is wrong.
RELIABLE_METHODS = {"pdftotext", "html", "xlsx", "docx"}

# Documents the parser cannot be expected to read, with the reason. A
# disagreement here is reported, never raised.
PARSER_BLIND: dict[str, str] = {
    # A database report whose four column headers sit on one line and whose
    # values sit, column-aligned, on two others - there is no label/value pair
    # on any line to match.
    "douglas_2025_q1.pdf": "column-aligned database report, no label/value lines",
    "douglas_2025_q2.pdf": "column-aligned database report, no label/value lines",
    "douglas_2025_q2_v2.pdf": "column-aligned database report, no label/value lines",
    "douglas_2025_q2_v3.pdf": "column-aligned database report, no label/value lines",
    "douglas_2025_q2_v4.pdf": "column-aligned database report, no label/value lines",
    "douglas_2025_q3.pdf": "column-aligned database report, no label/value lines",
    "douglas_2025_q3_v2.pdf": "column-aligned database report, no label/value lines",
    "douglas_2026_q1.pdf": "column-aligned database report, no label/value lines",
    "douglas_2026_q2.pdf": "column-aligned database report, no label/value lines",
    # PDFs whose "text layer" is itself OCR output, so `pdftotext` returns the
    # same damaged characters a scan would. Both were re-read from the rendered
    # page during authoring and the OCR layer lost a digit in each: it gives
    # 47 where Taylor's form prints 41 responses, and 274 where Chatham's
    # prints 214. The readings are right; this is what the cross-check is for.
    "taylor_2025_q1.pdf": "text layer is OCR output, digits are corrupt (47 for 41)",
    "chatham_2025_q4.pdf": "text layer is OCR output, digits are corrupt (274 for 214)",
    # A sworn affidavit in prose that puts two statutory counts in one
    # sentence - "... was 26, and the total number of responses ... was 23" -
    # so the parser's take-the-last-number-on-the-line rule reads the second
    # count for both. The readings follow the sentence.
    "putnam_2025_q1.html": "prose affidavit, two statutory counts per sentence",
    # Saved pages that carry several filings at once (a blog's sidebar, an
    # accumulating table); the parser reads the page, not one post.
    "jeff_davis_2025_q3.html": "saved blog page also lists other quarters",
    "jeff_davis_2025_q4.html": "saved blog page also lists other quarters",
    "jeff_davis_2026_q1.html": "saved blog page also lists other quarters",
    "jeff_davis_2026_q2.html": "saved blog page also lists other quarters",
}


def cross_check(readings: pl.DataFrame, manifest: TransformManifest) -> None:
    """Parse every machine-readable filing again and compare to the readings.

    Scope, and why it is narrow:

    * **Single-period filings only.** Where one artifact carries several
      quarters the parser cannot know which column belongs to which; the
      readings carry the period labels that resolve it.
    * **Documents with exact text only** - a real PDF text layer, HTML, XLSX,
      DOCX. Scans are deliberately not OCR'd here: Tesseract's read of these
      pages is the unreliable thing the readings exist to replace (Appling's
      five values OCR as ``aad``, ``1``, ``"``, blank and ``b``), so a
      disagreement would carry no information, and OCR'ing 166 scans would add
      twenty minutes to every run for that non-signal. Those documents are
      counted as ``no_text_layer``.

    What remains is the set where both sides claim to read the same exact
    characters, so any disagreement is a real error in one of them and the
    transform stops.
    """
    single = (
        readings.group_by("file")
        .agg(pl.len().alias("periods"))
        .filter(pl.col("periods") == 1)["file"]
        .to_list()
    )
    by_file = {row["file"]: row for row in readings.iter_rows(named=True)}

    agree = disagree = unparsed = 0
    scanned: list[str] = []
    conflicts: list[str] = []
    for name in sorted(single):
        row = by_file[name]
        path = BRONZE_DIR / name
        if not _extract.has_exact_text(path):
            scanned.append(name)
            continue
        parsed = _extract.parse_report(path)
        reliable = parsed.method in RELIABLE_METHODS and name not in PARSER_BLIND
        for source_field, field in zip(SOURCE_METRIC_FIELDS, METRIC_COLUMNS):
            got, expected = parsed.values.get(source_field), row[field]
            if got is None:
                unparsed += 1
                continue
            if expected is not None and got == expected:
                agree += 1
                continue
            disagree += 1
            detail = (
                f"{name} {field}: parser={got} reading={expected} "
                f"(method={parsed.method}, "
                f"line={parsed.evidence.get(source_field, '')!r})"
            )
            if reliable:
                conflicts.append(detail)
            else:
                logger.info("cross-check (advisory): %s", detail)

    checked = agree + disagree
    manifest.add_note(
        "parser_cross_check",
        {
            "documents_in_readings": int(readings["file"].n_unique()),
            "documents_multi_period": int(readings["file"].n_unique() - len(single)),
            "documents_compared": len(single) - len(scanned),
            "documents_no_text_layer": len(scanned),
            "scope_note": (
                "Counts are taken after the excluded filings are dropped, so "
                "they do not sum to the 323 documents in bronze: a filing "
                "excluded for covering a month or six months never reaches "
                "the cross-check, and one that lost only some of its periods "
                "may stop being multi-period."
            ),
            "compared_fields": checked,
            "agreed": agree,
            "disagreed": disagree,
            "not_parsed": unparsed,
            "agreement_rate": round(agree / checked, 4) if checked else None,
            "hard_conflicts": conflicts,
        },
    )
    logger.info(
        "Parser cross-check: %d/%d fields agree (%.1f%%), %d unparsed",
        agree,
        checked,
        100 * agree / checked if checked else 0.0,
        unparsed,
    )
    if conflicts:
        raise ValueError(
            "Parser and verified reading disagree on "
            f"{len(conflicts)} field(s) of machine-readable documents, where "
            "both claim to read the same exact characters. Resolve each "
            "against the source before publishing:\n  " + "\n  ".join(conflicts)
        )


# =============================================================================
# 5. Collapse duplicates, then sum facilities
# =============================================================================


def collapse_duplicate_filings(
    df: pl.DataFrame, manifest: TransformManifest
) -> pl.DataFrame:
    """One row per (county, year, quarter, facility), asserting agreement.

    Several jurisdictions republish the same filing: Decatur posts a four-page
    bundle of its 2025 quarters *and* the individual forms, Forsyth's "past
    reports" page repeats its current one. Those are the same numbers twice, so
    one is kept. If two filings for one facility-quarter DISAGREE they are not
    a republication and the transform stops - silently picking one would
    publish a figure no reviewer chose.
    """
    keys = ["county_fips", "year", "quarter", "reporting_facility"]
    groups = df.group_by(keys).agg(
        pl.col("file"),
        pl.col("period_index"),
        *[pl.col(c).unique() for c in METRIC_COLUMNS],
    )
    conflicting = groups.filter(
        pl.any_horizontal(pl.col(c).list.len() > 1 for c in METRIC_COLUMNS)
    )
    if conflicting.height:
        lines = [
            f"{r['county_fips']} {r['year']} {r['quarter']} "
            f"{r['reporting_facility']}: files={r['file']} "
            + ", ".join(f"{c}={r[c]}" for c in METRIC_COLUMNS)
            for r in conflicting.iter_rows(named=True)
        ]
        raise ValueError(
            "Two filings for the same facility-quarter report different "
            "numbers:\n  " + "\n  ".join(lines)
        )

    collapsed = (
        df.sort(["file", "period_index"])
        .group_by(keys, maintain_order=True)
        .agg(
            *[pl.col(c).first() for c in METRIC_COLUMNS],
            pl.col("file").alias("_files"),
        )
    )
    dropped = df.height - collapsed.height
    if dropped:
        repeats = collapsed.filter(pl.col("_files").list.len() > 1)
        for row in repeats.iter_rows(named=True):
            manifest.record_filtered(
                year=int(row["year"]),
                count=len(row["_files"]) - 1,
                reason=(
                    f"republication of the same filing collapsed "
                    f"({row['county_fips']} {row['year']} {row['quarter']}): "
                    f"{row['_files']}"
                ),
            )
    return collapsed.drop("_files")


def sum_facilities(df: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Sum every § 42-4-16 filer in a county-quarter into one county row.

    Almost every county-quarter has exactly one filer. Where a municipal
    detention facility files alongside the county jail the two cover disjoint
    populations - a person booked into the East Point city jail is not booked
    into the Fulton County Jail - so the sum is the county's total.

    NULL is preserved as NULL rather than treated as zero: a facility whose
    form omits a statutory row has not reported it, so the county total for
    that field is unknown too.
    """
    multi = (
        df.group_by(["county_fips", "year", "quarter"])
        .agg(pl.col("reporting_facility"))
        .filter(pl.col("reporting_facility").list.len() > 1)
    )
    for row in multi.iter_rows(named=True):
        manifest.record_reclassified(
            year=int(row["year"]),
            count=len(row["reporting_facility"]),
            reason=(
                f"{row['county_fips']} {row['year']} {row['quarter']}: more than "
                "one § 42-4-16 filer in the county that quarter ("
                + " + ".join(sorted(row["reporting_facility"]))
                + "); the county row is their sum"
            ),
        )
    return df.group_by(["year", "quarter", "county_fips"]).agg(
        *[
            pl.when(pl.col(c).is_null().any())
            .then(None)
            .otherwise(pl.col(c).sum())
            .alias(c)
            for c in METRIC_COLUMNS
        ]
    )


# =============================================================================
# 6. Contract
# =============================================================================

FUNNEL_NOTE = (
    "The five counts are meant to narrow at every step - bookings, then LESC "
    "inquiries, then responses, then responses indicating unlawful presence, "
    "then detainers - and about one county-quarter in nine publishes a chain "
    "that cannot be literally true, most often more detainers than "
    "responses indicating unlawful presence. Nothing validates these forms "
    "before a sheriff posts them. The published figure is preserved rather "
    "than corrected, so a value here is always what the jurisdiction filed. "
    "The exact count is "
    "on the topic's transform manifest, broken down by which link broke."
)

# `limitations` is emitted as one cleaned paragraph (whitespace collapses), so
# this is written as continuous prose rather than a bullet list.
LIMITATIONS = " ".join(
    [
        "Coverage is partial and uneven, and a missing county-quarter means NOT"
        " COLLECTED, never zero detainers: 91 of Georgia's 159 counties are"
        " represented and few have a complete run. There is no central"
        " repository, index, dataset or API for these reports - each"
        " jurisdiction posts to its own website on its own schedule - so the"
        " corpus is what a sweep of all 159 counties reached on 2026-09-07."
        " Absence here is not a finding of non-compliance, and a statewide"
        " total over time would trace the sweep's reach as much as any trend.",
        "The counts are not comparable across counties without the screening"
        " columns. A jail that queries the LESC on every booking will record"
        " more detainers than one that queries almost none at identical"
        " underlying population - Fulton ran 89 inquiries against 5,480"
        " bookings in a quarter while Coffee ran 714 against 714."
        " num_detainers is a joint product of jail population and screening"
        " policy, and the reports do not separate them.",
        FUNNEL_NOTE,
        "There is no mandated form: counties use at least eight layouts and"
        " their own wording, and a few appear to report a foreign-born or"
        " screened subtotal in the total-bookings row. A figure is published"
        " as filed, under the statutory field its printed label actually"
        " means - and withheld where the label means something else. That"
        " affects section 42-4-16(a)(4) most: of its 28 NULLs in 340"
        " county-quarters, 9 filings carry no such row at all, 1 prints the"
        " row with an empty cell, and 18 print a figure that is not (a)(4) -"
        " 14 a 'Responses of Foreign-Born' count, which is broader than"
        " unlawful presence, and 4 a combined 'Detainers / Confirmations'"
        " row reporting one number for two statutory fields. The printed"
        " label of every value, published or withheld, is in the transform's"
        " readings.csv.",
        "The row is the county, not one jail. Where a municipal detention"
        " facility filed alongside the county jail the row is the sum of both"
        " - East Point Police Department with the Fulton County Sheriff for"
        " 2025 Q3. Hart County's only filing is from Hartwell Municipal Jail,"
        " not the county sheriff.",
        "The reports say nothing about what followed a detainer: whether it"
        " was honored, how long anyone was held, or whether ICE took custody."
        " For detainers as ICE records issuing them see"
        " immigration/ice_detainers - a different measurement, from a federal"
        " FOIA release, counting what ICE says it prepared rather than what"
        " the receiving jail says it got.",
        "Quarters before 2025 Q1 are voluntary: section 42-4-16 took effect"
        " 2024-12-31, so the 2024 rows are the handful of jurisdictions that"
        " filed early and are not a statewide series. 2026 Q2 is the last"
        " quarter that had closed when the reports were collected.",
    ]
)

# The statutory funnel, as two authored checks. The bronze structure doc's
# ETL consideration 14 asks for it by name: without it a future refresh that
# swaps two rows, or reads a screened subtotal into (a)(1), ships silently.
#
# It cannot be asserted outright - the jurisdictions publish 30-odd chains
# that cannot be literally true, and those are preserved (FUNNEL_NOTE). So it
# is split: the one link that holds in every row is asserted strictly, and the
# whole chain is bounded at a threshold slightly above its measured exception
# rate, which documents that rate on the contract and fires if it moves.
FUNNEL_LINKS = [
    ("num_lesc_inquiries", "num_inmates_booked"),
    ("num_lesc_responses", "num_lesc_inquiries"),
    (FIELD_UNLAWFUL_PRESENCE, "num_lesc_responses"),
    ("num_detainers", FIELD_UNLAWFUL_PRESENCE),
]


# The reviewed ceiling on funnel exceptions. FIXED, not derived from the run
# being validated: a threshold recomputed as `measured + headroom` would move
# with whatever the transform produced and pass by construction, which is the
# opposite of a regression guard. 37 rows break the chain today; 47 leaves
# room for an ordinary refresh and still fires long before a parsing or
# column-order regression (which breaks the chain in a large fraction of
# rows) could ship. Raising it is a review decision, and the transform stops
# rather than emitting a bound it does not meet.
MAX_FUNNEL_VIOLATIONS = 47


def funnel_quality_checks(violations: int) -> list[dict]:
    """Build the two funnel checks around the fixed reviewed ceiling."""
    if violations >= MAX_FUNNEL_VIOLATIONS:
        raise ValueError(
            f"{violations} rows break the statutory funnel, at or above the "
            f"reviewed ceiling of {MAX_FUNNEL_VIOLATIONS}. This is what the "
            "bound exists to catch: check the readings and the column order "
            "before raising MAX_FUNNEL_VIOLATIONS."
        )
    threshold = MAX_FUNNEL_VIOLATIONS
    chain = " >= ".join(["num_inmates_booked"] + [a for a, _ in FUNNEL_LINKS])
    any_link = " OR ".join(f"{a} > {b}" for a, b in FUNNEL_LINKS)
    return [
        {
            "name": "detainers_within_bookings",
            "description": (
                "Immigration detainers never exceed inmates booked. The one "
                "link of the statutory funnel that holds in every published "
                "row, and the check that catches a form whose bookings row "
                "counts a screened subset rather than all bookings."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) AS violations FROM {object} "
                "WHERE num_detainers > num_inmates_booked"
            ),
            "mustBe": 0,
        },
        {
            "name": "statutory_funnel_exceptions_bounded",
            "description": (
                f"Rows breaking the statutory chain {chain} stay under the "
                f"reviewed ceiling of {MAX_FUNNEL_VIOLATIONS} "
                f"({violations} at build time). "
                "These are the jurisdictions' own published figures, "
                "preserved rather than corrected (see limitations); the "
                "bound exists so a parsing or column-order regression, "
                "which would break the chain far more often, cannot ship "
                "unnoticed."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) AS violations FROM {{object}} WHERE {any_link}"
            ),
            "mustBeLessThan": threshold,
        },
    ]


CONTRACT_COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2025,
        "description": (
            "Calendar year of the reporting quarter, taken from the filing "
            "itself - never from the URL it was downloaded from, which for "
            "WordPress sites is the upload year and is routinely a year off."
        ),
    },
    {
        "name": "quarter",
        "type": "string",
        "nullable": False,
        "validValues": QUARTER_VALUES,
        "example": "q2",
        "short_description": "Calendar quarter the report covers.",
        "description": (
            "Calendar quarter the filing reports: 'q1' (January-March) "
            "through 'q4' (October-December). One row per reporting quarter, "
            "with no monthly grain and no annual total - a year's quarters "
            "appear only where the jurisdiction filed them, so summing an "
            "incomplete set understates the year. § 42-4-16 is a quarterly "
            "duty, but a few jurisdictions file otherwise: eight filings that "
            "cover a single month or a six-month span are excluded rather "
            "than forced into a quarter, and a handful of retained filings "
            "state a window a day or two off the calendar boundary (Gwinnett "
            "reports 31 March to 28 June as its second quarter), which is "
            "placed on the quarter its midpoint falls in."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "nullable": False,
        "example": "13121",
        "description": (
            "5-digit FIPS of the county whose jail filed the report. Where a "
            "municipal detention facility filed alongside the county jail, the "
            "row is the sum of both filings."
        ),
    },
    {
        "name": "num_inmates_booked",
        "type": "int64",
        "unit": "count",
        "example": 5480,
        "null_meaning": (
            "the filing's form has no total-bookings row, or its first row "
            "counts something else (Hartwell Municipal Jail reports 'criminal "
            "aliens booked')"
        ),
        "short_description": "Inmates booked into the jail that quarter.",
        "description": (
            "§ 42-4-16(a)(1): total inmates booked into the county jail or "
            "municipal detention facility during the quarter. The denominator "
            "for everything else in the table. A handful of jurisdictions "
            "appear to report a foreign-born or screened subtotal here instead "
            "of total bookings - the value is published as filed."
        ),
    },
    {
        "name": "num_lesc_inquiries",
        "type": "int64",
        "unit": "count",
        "example": 89,
        "null_meaning": (
            "the filing's form has no LESC-inquiries row, or prints a "
            "non-numeric placeholder in it - all three NULLs are Spalding, "
            "which filed 'PENDING' for 2025 Q1 and 'N/A' for Q2 and Q3"
        ),
        "short_description": "Inquiries the jail sent to the DHS LESC.",
        "description": (
            "§ 42-4-16(a)(2): inquiries the jail made to the U.S. Department of "
            "Homeland Security's Law Enforcement Support Center (or another "
            "federal agency) about the immigration status or prior arrests of "
            "foreign-born inmates. This is the screening-effort column, and it "
            "is what makes the detainer count interpretable: some jails query "
            "on every booking and some query almost never."
        ),
    },
    {
        "name": "num_lesc_responses",
        "type": "int64",
        "unit": "count",
        "example": 38,
        "null_meaning": (
            "the filing's form has no responses-received row (Forsyth's own "
            "layout, Cobb's four-bullet letter, Hartwell Municipal Jail), or "
            "prints a non-numeric placeholder in it (Spalding filed 'PENDING' "
            "and 'N/A' for three quarters)"
        ),
        "short_description": "Responses the LESC sent back.",
        "description": (
            "§ 42-4-16(a)(3): responses received back from the LESC for the "
            "inquiries in the previous column."
        ),
    },
    {
        "name": FIELD_UNLAWFUL_PRESENCE,
        "type": "int64",
        "unit": "count",
        "example": 38,
        "label": "Responses indicating unlawful presence",
        "null_meaning": (
            "the filing's form has no such row (the jail-management-system "
            "printouts and the Chatham/Glynn alternate layouts omit it), or "
            "its row counts something other than § 42-4-16(a)(4) and was "
            "withheld - a 'Responses of Foreign-Born' row, which is broader "
            "than unlawful presence, or a combined 'Detainers / Confirmations' "
            "row that reports one number for two statutory fields"
        ),
        "short_description": (
            "Federal responses the jail recorded as indicating unlawful presence."
        ),
        "description": (
            "O.C.G.A. § 42-4-16(a)(4): the number of federal responses, among "
            "those in num_lesc_responses, that the reporting jail recorded as "
            "indicating a foreign-born inmate's unlawful presence under the "
            "definition in § 42-4-14. The classification is the one the "
            "federal response gave, as the jail reported it: Georgia Civic "
            "Data has not independently verified it, it is not a criminal "
            "conviction, and the column counts responses, not unique people. "
            "Foreign-born is not the same as unlawfully present - a "
            "foreign-born inmate can be lawfully present - so this is the "
            "subset of responses about foreign-born inmates that indicated "
            "unlawful presence. The sparsest column in the table: NULL in 28 "
            "of 340 county-quarters (8%), in three ways. Nine filings carry "
            "no such row at all - the jail-management-system printouts "
            "(Atkinson, Jasper, Tift, Ware) and the Chatham and Glynn "
            "alternate statistical reports. One prints the row and leaves the "
            "cell empty (Baldwin, 2026 Q1). The remaining 18 print a figure "
            "that is not this field and are withheld here: 14 labelled "
            "'Responses of Foreign-Born', which counts a broader group than "
            "unlawful presence, and 4 Barrow quarters printing one number "
            "under a combined 'Detainers / Confirmations' label."
        ),
    },
    {
        "name": "num_detainers",
        "type": "int64",
        "unit": "count",
        "key_metric": True,
        "example": 37,
        "null_meaning": "the filing's form has no detainers row",
        "short_description": "ICE immigration detainers the jail received.",
        "description": (
            "§ 42-4-16(a)(5): immigration detainers issued by U.S. Immigration "
            "and Customs Enforcement for prisoners in the jail during the "
            "quarter - the count the statute exists to surface, and the only "
            "recurring official measure of ICE detainer volume that is "
            "reported by the receiving Georgia jail itself. Read it against "
            "num_lesc_inquiries: a jail that queries LESC on every booking "
            "will show more detainers than one that queries almost none at "
            "identical population. The report says nothing about what happened "
            "next - whether the detainer was honored, how long anyone was "
            "held, or whether ICE took custody."
        ),
    },
]


# =============================================================================
# 7. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    readings = load_readings(manifest)
    logger.info(
        "Readings: %d filing-periods across %d filings, %d counties",
        readings.height,
        readings["file"].n_unique(),
        readings["county_fips"].n_unique(),
    )
    cross_check(readings, manifest)

    facility_rows = collapse_duplicate_filings(readings, manifest)
    df = sum_facilities(facility_rows, manifest)
    df = df.with_columns(pl.lit("county").alias("detail_level"))

    df = harmonize_columns([df], STANDARD_COLUMNS, TARGET_TYPES)[0]
    assert_no_natural_key_collisions(df, NATURAL_KEYS, METRIC_COLUMNS)
    # No-op for this topic (every row is a county row, so nothing is nulled),
    # but routed through the shared helper so transform output and
    # check_geography_nulling can never diverge.
    df = null_aggregate_geography(
        df,
        "detail_level",
        IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    df = df.sort(["year", "quarter", "county_fips"])

    manifest.record_categorical(
        column="quarter",
        map_dict=QUARTER_MAP,
        bronze_series=readings["quarter_num"].cast(pl.Utf8),
        gold_series=df["quarter"],
    )
    manifest.record_gold_from_dataframe(df)
    manifest.compute_metric_stats(df, METRIC_COLUMNS)

    # Measured here and handed to both the manifest and the bounded contract
    # check, so the published threshold and the recorded count cannot drift
    # apart. Same link list the checks use.
    funnel = df.filter(
        pl.any_horizontal(pl.col(a) > pl.col(b) for a, b in FUNNEL_LINKS)
    ).height
    manifest.add_note(
        "funnel_violations",
        {
            "rows": funnel,
            "share": round(funnel / df.height, 4) if df.height else None,
            "by_link": {
                f"{a} > {b}": df.filter(pl.col(a) > pl.col(b)).height
                for a, b in FUNNEL_LINKS
            },
            "handling": "preserved as published (data-cleaning-standards §4b)",
        },
    )
    logger.info(
        "Funnel violations preserved as published: %d of %d rows", funnel, df.height
    )

    validate_output(df, required_non_null=NATURAL_KEYS, log_only=False)
    export_to_parquet(
        df,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "The quarterly immigration reports Georgia county jails and "
            "municipal detention facilities publish under O.C.G.A. § 42-4-16 "
            "(HB 1105, the Georgia Criminal Alien Track and Report Act of "
            "2024). For each county and calendar quarter: inmates booked, "
            "inquiries the jail made to the federal Law Enforcement Support "
            "Center about foreign-born inmates, responses received, responses "
            "saying an inmate is unlawfully present, and immigration detainers "
            "issued by ICE. Collected filing by filing from 91 jurisdictions' "
            "own websites - there is no central repository - and read from the "
            "published page."
        ),
        title="ICE Detainers Reported by Georgia Jails",
        summary=(
            "Detainers ICE lodged at Georgia county jails and municipal "
            "detention facilities, quarter by quarter, with the LESC "
            "screening behind them - as the jails themselves published it "
            "under O.C.G.A. § 42-4-16. Assembled filing by filing from 91 of "
            "Georgia's 159 counties; coverage is partial and a missing "
            "county-quarter means not collected, not zero."
        ),
        columns=CONTRACT_COLUMNS,
        source=(
            "Individual Georgia sheriffs' offices and county governments - "
            "quarterly jail reports published under O.C.G.A. § 42-4-16, "
            "collected and catalogued by Georgia Civic Data"
        ),
        source_url="https://law.justia.com/codes/georgia/title-42/chapter-4/article-1/section-42-4-16/",
        update_frequency="quarterly",
        year_range=(COVERAGE_FIRST[0], COVERAGE_LAST[0]),
        # No suppression anywhere in this source: the jurisdictions publish
        # these counts in full and this topic is exempt from the domain's
        # county-cell rule, so a NULL always means the form did not report the
        # field, never a withheld small cell. Each column's null_meaning says
        # which.
        suppressed_to_null=False,
        zero_is_real=True,
        quality_checks=funnel_quality_checks(funnel),
        limitations=LIMITATIONS,
        # 2.0.0 (2026-09): breaking - `num_responses_illegal_alien` renamed to
        # `num_responses_unlawful_presence`; no alias is kept. Values unchanged.
        version="2.0.0",
        search_aliases={
            "en": [
                "HB 1105 reports",
                "jail immigration reports",
                "jail detainer reports",
                "jail ICE holds",
                "LESC inquiries",
                "unlawful presence checks",
                "undocumented inmates",
                "immigrant jail bookings",
                "migrant inmates",
                "municipal police jails",
            ],
            "es": [
                "informes HB 1105",
                "informes de inmigración",
                "retenciones de ICE",
                "consultas LESC",
                "presos indocumentados",
                "inmigrantes en cárceles",
                "migrantes en cárceles",
                "cárceles de policía",
                "centros de detención",
            ],
        },
    )

    run_topic_validation(GOLD_DIR)


if __name__ == "__main__":
    main()

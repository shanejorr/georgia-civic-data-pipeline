"""Shared bronze logic for the four pathway-completion derived topics.

The Georgia Insights "Pathways Graduation Rates" workbooks (one xlsx per
cohort year, 2021-2025) publish, per (year, district, school), four
INDEPENDENT per-area rates: the four-year adjusted cohort graduation rate
of the students who completed that area's pathway (Advanced Academic,
World Language, Fine Arts, CTAE) — among cohort members who completed the
pathway, the share earning a regular diploma within four years. Each rate
has its own denominator (that area's completers), and a student who
completed more than one pathway is counted in each area. The four rates
are four different measure events, so the education §2a restructure
(2026-07) retired the single `pathway_graduation_rate` topic and split it
into four single-metric topics that all read THIS shared bronze source
(`data/bronze/education/georgiainsights/pathway_graduation_rate/` — the
bronze dir keeps the retired topic's name, like the
`enrollment_by_subgroup_programs` shared-bronze precedent):

    * `pathway_completion_advanced_academic` — advanced_academic_pathway_rate
    * `pathway_completion_ctae`             — ctae_pathway_rate
    * `pathway_completion_fine_arts`        — fine_arts_pathway_rate
    * `pathway_completion_world_language`   — world_language_pathway_rate

NAMING (corrected 2026-09, data review Fix 1). The split renamed the
family to `pathway_completion_*` on the belief that the upstream
"graduation rate" label was a misnomer and the metric was the share of
each graduating cohort completing a pathway (the CCRPI Readiness "Pathway
Completion" indicator). That reading was wrong: the bronze CTAE state
rows (97.12 / 97.75 / 98.24 for 2022-2024) match GaDOE's press releases
for the "CTAE graduation rate" — the graduation rate of students who
complete a Career Pathway — to the hundredth, and Georgia's ESSA state
plan defines the same per-area completer construct for all four areas.
The served prose in the four transforms was corrected without any change
to the values; the topic ids and `*_pathway_rate` column names were kept
pending a separate rename decision. The 2025 file, ingested 2026-10-24,
fits the same reading: its state CTAE value, 98.45, matches GaDOE's
2026-01-13 release on the cohort 2025 CTAE graduation rate.

2025 FILE (ingested 2026-10-24). Same 9 columns in the same order as
2021-2024, so it matches the single era signature with no logic change.
Its only sheet is named `2023` (a reused template); the reader opens the
first sheet and the year comes from COHORT YEAR, cross-checked against the
filename year, never from the sheet name. It suppresses with NA/TFS only
and publishes no 0 cell, so the no-zero regime from 2022 holds and the
2021 mask below (which reads only 2021 and 2022) is unaffected.

CRITICAL SHARED STEP — the 2021 zero-encoded suppression mask, in two
stages. The 2021 file has no text suppression markers and instead encodes
"no pathway completers" as 0.0 (368 zero cells; 2022-2025 publish none).

  1. Joint all-four-zero mask (47 rows, re-verified): a 2021 row where ALL
     FOUR rates are exactly 0 is NULLed in every column. That joint
     condition is only computable on the combined four-rate frame, so it
     MUST run here, before any per-topic column selection — a single-column
     transform cannot detect it.
  2. Per-column 2022 lookback (2026-09-05, data review Judgment Call 1,
     owner-confirmed): of the 180 zero cells surviving stage 1, a cell is
     NULLed when its (district_code, school_code) identity — matched
     NULL-safe, so district rows match district rows — carries an NA/TFS
     marker in the SAME column in the 2022 workbook (171 cells: AA 21,
     WL 101, FA 36, CTAE 13). The 2022 marker is the source's own statement
     that the entity had no (or too few) completers of that pathway, and
     one case is provable: 2021 Bleckley County (612) publishes district
     CTAE 100 and Bleckley County High School (0105) CTAE 100, so Success
     Academy (0115) CTAE 0 cannot be a 0% rate. Stage 2 is per column, not
     per row — a row can be masked in one area and keep a numeric rate in
     another. The 9 remaining 2021 zero cells are PRESERVED as published
     because 2022 offers no evidence either way: 6 whose identity is absent
     from the 2022 file (721/0391 Alternative Education Center at Morgan:
     AA, WL, FA; 721/0392 Performance Learning Center: WL, FA; 772/0110
     Morris Innovative High School: FA) and 3 that are numeric (100) in
     2022 (602 Atkinson County district + 602/0103 Atkinson County High
     School: WL; 761/0212 KIPP Atlanta Collegiate Academy: CTAE). After
     both stages 2021 keeps AA 1, WL 4, FA 3, CTAE 1 zero cells.

On the combined frame a 2022 NULL IS the NA/TFS marker: the shared reader
NULLs those tokens at read, the 2022 rate columns contain no other
non-numeric token and no empty cell (re-verified 2026-09-05), and each
topic's `no_zero_rates_from_2022` contract check guards the no-zero regime.
The old four-column `no_all_zero_pathway_rows` contract check cannot exist
on the split topics; it is replaced by the hard assertions in
``build_masked_combined`` — exactly ``EXPECTED_2021_MASKED_ROWS`` joint rows
and exactly ``EXPECTED_2021_LOOKBACK_MASKED_CELLS[col]`` lookback cells per
column; any other count means the bronze changed, halt for re-analysis —
plus each topic's unit-derived range check.

Everything the four transforms must agree on lives here: bronze reading,
the "ALL" sentinel translation and zfill, detail-level derivation, the
0-100 -> 0-1 rescale, the collision guard + defensive dedup, geography
nulling, and the two-stage 2021 mask. Each derived transform selects its
one rate column and owns its contract/prose. All row identities are preserved
in every topic (a NULL rate is suppression, and the row keeps the entity
in the universe), so the four gold tables have identical (year, geography)
row sets.
"""

from __future__ import annotations

import logging
from pathlib import Path

import polars as pl

from src.utils.readers import (
    extract_year_from_filename,
    list_bronze_files,
    read_bronze_file,
)
from src.utils.transformers import (
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_detail_level,
    detect_era_by_columns,
    harmonize_columns,
    null_aggregate_geography,
)
from src.utils.validators import EDUCATION_DOMAIN_CONFIG

logger = logging.getLogger(__name__)

BRONZE_DIR = Path("data/bronze/education/georgiainsights/pathway_graduation_rate")
SOURCE_URL = "https://georgiainsights.gadoe.org/data-downloads/"
SOURCE_NAME = "Georgia Insights (GaDOE)"

# Served coverage caveat shared by all four topics, appended to each one's
# custom `limitations` text (written once here, not four times).
SERIES_START_LIMITATION = (
    "The series starts with the 2021 cohort because the Georgia Insights "
    "downloads do: no 2020 or earlier file is published, although GaDOE "
    "computed these completer graduation rates for earlier cohorts (Georgia's "
    "ESSA state plan quotes them)."
)

# Aggregate-row sentinel in SYSTEM ID / SCHOOL ID. Becomes NULL in gold.
AGGREGATE_SENTINEL = "ALL"

# Single era: all five 2021-2025 files share the same 9-column schema.
# (The key was `era_1_2021_2024` before the 2025 file; it reaches only
# the manifest's files_processed era label.)
ERA_SIGNATURES: dict[str, list[str]] = {
    "era_1_2021_2025": [
        "COHORT YEAR",
        "SYSTEM ID",
        "SCHOOL ID",
        "ADVANCED ACADEMIC",
        "WORLD LANGUAGE",
        "FINE ARTS",
        "CTAE",
    ],
}

COLUMN_RENAME_MAP: dict[str, str] = {
    "COHORT YEAR": "year",
    "SYSTEM ID": "district_code",
    "SCHOOL ID": "school_code",
    "ADVANCED ACADEMIC": "advanced_academic_pathway_rate",
    "WORLD LANGUAGE": "world_language_pathway_rate",
    "FINE ARTS": "fine_arts_pathway_rate",
    "CTAE": "ctae_pathway_rate",
}

# The four independent per-area rates carried by the combined frame.
PATHWAY_RATE_COLUMNS: list[str] = [
    "advanced_academic_pathway_rate",
    "world_language_pathway_rate",
    "fine_arts_pathway_rate",
    "ctae_pathway_rate",
]

COMBINED_COLUMNS: list[str] = [
    "year",
    "district_code",
    "school_code",
    "detail_level",
    *PATHWAY_RATE_COLUMNS,
]

_TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "district_code": pl.Utf8,
    "school_code": pl.Utf8,
    "detail_level": pl.Utf8,
    **{c: pl.Float64 for c in PATHWAY_RATE_COLUMNS},
}

NATURAL_KEYS: list[str] = ["year", "district_code", "school_code", "detail_level"]

# The year whose rates zero-encode suppression, and the first NA/TFS year,
# whose markers confirm a surviving 2021 zero cell as suppression.
ZERO_ENCODED_YEAR = 2021
LOOKBACK_YEAR = 2022

# Stage 1 — the 2021 all-four-zero suppression mask affects exactly this
# many rows (re-verified against bronze). A different count on a future run
# means the bronze changed — halt for re-analysis instead of silently
# masking.
EXPECTED_2021_MASKED_ROWS = 47

# Stage 2 — the per-column 2022 lookback: how many 2021 zero cells surviving
# stage 1 carry NA/TFS in the same column in 2022 (measured 2026-09-05: 171
# of 180; the other 9 — 6 identities absent from 2022, 3 numeric there —
# stay as published, leaving AA 1, WL 4, FA 3, CTAE 1 zero cells in 2021).
# Asserted exactly, per column, for the same reason as the row count above.
EXPECTED_2021_LOOKBACK_MASKED_CELLS: dict[str, int] = {
    "advanced_academic_pathway_rate": 21,
    "world_language_pathway_rate": 101,
    "fine_arts_pathway_rate": 36,
    "ctae_pathway_rate": 13,
}

LOOKBACK_MASK_REASON = (
    "zero_encoded_suppression_2021_confirmed_by_2022_marker: 2021 zero cell "
    "whose (district_code, school_code) identity carries NA/TFS in this same "
    "column in the 2022 workbook — the source's own 'no completers' / 'too "
    "few completers' statement for the entity, so the 2021 0 is its "
    "zero-encoded form, not a 0% rate. Per-column lookback on the shared "
    "four-rate frame after the joint all-four-zero mask; 2021 zero cells "
    "whose identity is absent from 2022, or numeric there, are preserved as "
    "published."
)


def zero_encoding_limitation(rate_column: str, kept: int, kept_detail: str) -> str:
    """Served 2021 zero-encoding caveat for one topic's custom ``limitations``.

    The family-wide counts (47 rows, 171 of 180 cells, 9 kept: 6 absent
    from 2022, 3 numeric there) are written once here. The topic's own
    count comes from ``EXPECTED_2021_LOOKBACK_MASKED_CELLS`` (asserted
    against bronze on every run) plus ``kept``, its zero cells preserved as
    published; ``kept_detail`` names them, as a full sentence.
    """
    masked = EXPECTED_2021_LOOKBACK_MASKED_CELLS[rate_column]
    return (
        "2021 zero-encoding: the 2021 bronze file carries no text suppression "
        "markers (unlike the 'NA'/'TFS' used from 2022 on) and encodes 'no "
        "pathway completers' as 0.0. The 47 rows where all four sibling rates "
        "are exactly 0.0 are NULLed (implausible as genuine rates; the same "
        "row identities appear as NA/TFS in later years). Then, per column and "
        "matched on (district, school) identity, each surviving 2021 zero cell "
        "whose entity carries NA/TFS in the same column in 2022 (the source's "
        "own 'no/too few completers' statement for that entity) is NULLed: 171 "
        "of the 180 surviving 2021 zero cells across the four sibling rates "
        f"({masked} of this topic's {masked + kept}). The 9 remaining 2021 "
        "zeros are preserved as published because 2022 offers no evidence "
        "either way: 6 belong to schools absent from the 2022 file and 3 are "
        f"numeric in 2022. {kept_detail} Treat a 2021 0 with caution."
    )


def _transform_one_year(df: pl.DataFrame, year: int, era: str) -> pl.DataFrame:
    """One bronze file -> the combined-frame shape (all four rates)."""
    # Rename-coverage guard: an unmatched source column silently becomes
    # NULL in gold — the most common data-loss bug — so fail loudly.
    missing = [c for c in COLUMN_RENAME_MAP if c not in df.columns]
    if missing:
        raise ValueError(
            f"Year {year} ({era}): bronze missing expected column(s) "
            f"{missing}. Present: {sorted(df.columns)}"
        )
    df = df.rename(COLUMN_RENAME_MAP)

    # Name columns belong in the districts/schools dimensions, never in
    # the fact table.
    df = df.drop([c for c in ("SYSTEM NAME", "SCHOOL NAME") if c in df.columns])

    # "ALL" sentinels -> NULL BEFORE zfill (zfill would otherwise pad the
    # sentinel string and aggregate rows would leak fake geography keys).
    df = df.with_columns(
        pl.when(pl.col("district_code") == AGGREGATE_SENTINEL)
        .then(None)
        .otherwise(pl.col("district_code"))
        .alias("district_code"),
        pl.when(pl.col("school_code") == AGGREGATE_SENTINEL)
        .then(None)
        .otherwise(pl.col("school_code"))
        .alias("school_code"),
    )

    # The fourth quadrant (district "ALL" with a concrete school) is
    # structurally absent in every bronze file — raise if it ever appears,
    # because its detail level would be ambiguous.
    orphan = df.filter(
        pl.col("district_code").is_null() & pl.col("school_code").is_not_null()
    ).height
    if orphan:
        raise ValueError(
            f"Year {year}: {orphan} row(s) with district 'ALL' but a "
            f"concrete school code — unknown detail level"
        )

    # zfill(3) pads standard district codes while passing 7-digit
    # state-charter codes through; zfill(4) aligns the 3-char school codes
    # seen in 2021-2023 with the uniformly 4-char format of 2024-2025.
    df = df.with_columns(
        pl.col("district_code").str.zfill(3),
        pl.col("school_code").str.zfill(4),
    )

    # Detail level from the ID-null pattern (state = both NULL, district =
    # school NULL, school = both present).
    df = df.with_columns(
        pl.when(pl.col("district_code").is_null())
        .then(pl.lit("state"))
        .when(pl.col("school_code").is_null())
        .then(pl.lit("district"))
        .otherwise(pl.lit("school"))
        .alias("detail_level")
    )

    # Year cast, rate casts + 0-100 -> 0-1 rescale. NA/TFS already became
    # NULL at read via SUPPRESSION_VALUES; strict=False guards any residue.
    df = df.with_columns(
        pl.col("year").cast(pl.Int32, strict=False),
        *[
            (pl.col(c).cast(pl.Float64, strict=False) / 100.0).alias(c)
            for c in PATHWAY_RATE_COLUMNS
        ],
    )

    return df.select(COMBINED_COLUMNS)


def _read_one_file(path: Path, manifest: TransformManifest) -> pl.DataFrame | None:
    """Read one bronze workbook, cross-check its year, and record it.

    Returns the combined-frame shape for that cohort year, or None for an
    empty file. The year comes from the in-file COHORT YEAR column (never
    the sheet name: the 2025 workbook's only sheet is named `2023`) and
    must equal the filename year.
    """
    filename_year = extract_year_from_filename(path.name)
    if filename_year is None:
        raise ValueError(f"Cannot parse a year from filename: {path.name!r}")

    df, loss = read_bronze_file(path, return_loss=True)
    if df.height == 0:
        logger.warning("%s: bronze file is empty, skipping", path.name)
        return None

    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None:
        raise ValueError(
            f"{path.name}: could not detect era from columns {df.columns}. "
            f"Update ERA_SIGNATURES if this is a new schema."
        )

    # Year cross-check: exactly one COHORT YEAR value == filename year.
    year_vals = df["COHORT YEAR"].drop_nulls().unique().to_list()
    if len(year_vals) != 1:
        raise ValueError(
            f"{path.name}: expected exactly one COHORT YEAR value, found {year_vals}"
        )
    year = int(year_vals[0])
    if year != filename_year:
        raise ValueError(
            f"{path.name}: in-file COHORT YEAR {year} != filename year "
            f"{filename_year} — these agree in every known file"
        )

    manifest.record_read_loss(year, path.name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_file(path, year, era, df.height, df.columns)
    manifest.record_bronze(year, df.height)

    result = _transform_one_year(df, year, era)
    logger.info("Processed %s (year=%d): %d rows", path.name, year, result.height)
    return result


def build_masked_combined(
    manifest: TransformManifest, record_masked_columns: list[str]
) -> pl.DataFrame:
    """Read all bronze years and return the combined four-rate frame.

    Runs everything the four derived topics must share: per-file read with
    read-loss accounting, era detection, year cross-checks, harmonize +
    concat, the collision guard, defensive dedup, geography nulling, and
    the two-stage 2021 zero-encoding mask — the joint all-four-zero rows
    (hard assertion: exactly ``EXPECTED_2021_MASKED_ROWS``), then the
    per-column 2022 NA/TFS lookback (hard assertion per column:
    ``EXPECTED_2021_LOOKBACK_MASKED_CELLS``). See the module docstring.

    ``record_masked_columns`` — which columns' mask events to record on the
    caller's manifest (each derived topic passes just its own rate column,
    so its manifest only ledgers the column it actually publishes).
    """
    frames: list[pl.DataFrame] = []
    for path in list_bronze_files(BRONZE_DIR, extensions=[".xlsx"]):
        result = _read_one_file(path, manifest)
        if result is not None:
            frames.append(result)

    if not frames:
        raise ValueError(f"No bronze data produced any rows under {BRONZE_DIR}")

    frames = harmonize_columns(frames, COMBINED_COLUMNS, _TARGET_TYPES)
    combined = pl.concat(frames, how="vertical")

    # Collision guard BEFORE dedup: duplicate keys carrying divergent rates
    # would mean an alias-collapse/republish bug, not a tie to break.
    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=PATHWAY_RATE_COLUMNS
    )
    # Defensive dedup (one file per year, no cross-file overlap possible).
    # Tie-break on advanced_academic_pathway_rate is moot: the guard above
    # already proved any duplicate key carries identical rates in all four.
    combined = deduplicate_by_detail_level(
        combined,
        school_keys=["year", "district_code", "school_code"],
        district_keys=["year", "district_code"],
        state_keys=["year"],
        sort_col="advanced_academic_pathway_rate",
    )
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=EDUCATION_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    # Stage 1 — the joint 2021 all-four-zero suppression mask, applied
    # before stage 2 so the lookback sees only the zero cells that survive it.
    combined = _apply_joint_mask(combined, manifest, record_masked_columns)

    # Stage 2 — the per-column 2022 lookback (module docstring).
    return _apply_lookback_mask(combined, manifest, record_masked_columns)


def _apply_joint_mask(
    combined: pl.DataFrame,
    manifest: TransformManifest,
    record_masked_columns: list[str],
) -> pl.DataFrame:
    """Stage 1: NULL every rate on 2021 rows where all four rates are 0.

    The joint condition is only computable on the four-rate frame (module
    docstring). The matched row count is asserted against
    ``EXPECTED_2021_MASKED_ROWS`` so bronze drift halts loudly.
    """
    all_zero = pl.all_horizontal([pl.col(c) == 0.0 for c in PATHWAY_RATE_COLUMNS])
    joint_mask = (pl.col("year") == ZERO_ENCODED_YEAR) & all_zero
    affected = combined.filter(joint_mask).height
    if affected != EXPECTED_2021_MASKED_ROWS:
        raise ValueError(
            f"2021 all-four-zero suppression mask matched {affected} rows, "
            f"expected {EXPECTED_2021_MASKED_ROWS} — bronze changed; "
            f"re-analyze before masking."
        )
    for col in record_masked_columns:
        manifest.record_masked(
            column=col,
            count=affected,
            reason=(
                "2021 zero-encoded suppression: all four pathway rates "
                "exactly 0 in the shared bronze ('no pathway completers' "
                "encoding; 2022+ uses NA/TFS markers for the same row "
                "identities). Masked jointly across the four sibling "
                "topics before column selection."
            ),
            years=[ZERO_ENCODED_YEAR],
        )
    logger.info(
        "2021 zero-suppression mask: %d row(s) NULLed (joint all-four-zero "
        "condition computed on the shared frame)",
        affected,
    )
    return combined.with_columns(
        [
            pl.when(joint_mask).then(None).otherwise(pl.col(c)).alias(c)
            for c in PATHWAY_RATE_COLUMNS
        ]
    )


def _apply_lookback_mask(
    combined: pl.DataFrame,
    manifest: TransformManifest,
    record_masked_columns: list[str],
) -> pl.DataFrame:
    """Stage 2: NULL 2021 zero cells confirmed as suppression by 2022 markers.

    Per rate column, a ``ZERO_ENCODED_YEAR`` cell equal to 0 is set to NULL
    when its (district_code, school_code) identity — matched NULL-safe, so
    district rows match district rows and the state row matches itself — is
    NULL in the same column in ``LOOKBACK_YEAR``. On this frame a
    ``LOOKBACK_YEAR`` NULL is exactly an NA/TFS marker: the shared reader
    NULLs those tokens at read, and the 2022 rate columns hold no other
    non-numeric token and no empty cell (re-verified 2026-09-05). Cells whose
    identity is absent from the lookback year, or numeric there, are left as
    published. Each column's count is asserted against
    ``EXPECTED_2021_LOOKBACK_MASKED_CELLS`` so bronze drift halts loudly.
    """
    key = ["district_code", "school_code"]
    flags = {c: f"__{c}_marker_{LOOKBACK_YEAR}" for c in PATHWAY_RATE_COLUMNS}
    lookup = combined.filter(pl.col("year") == LOOKBACK_YEAR).select(
        *key, *[pl.col(c).is_null().alias(flags[c]) for c in PATHWAY_RATE_COLUMNS]
    )
    if lookup.height == 0:
        raise ValueError(
            f"No {LOOKBACK_YEAR} rows on the shared frame — the "
            f"{ZERO_ENCODED_YEAR} zero-cell lookback mask cannot run"
        )
    if lookup.unique(subset=key).height != lookup.height:
        raise ValueError(
            f"{LOOKBACK_YEAR} rows are not unique on {key} — the lookback "
            f"join would duplicate rows"
        )

    joined = combined.join(
        lookup, on=key, how="left", nulls_equal=True, maintain_order="left"
    )
    if joined.height != combined.height:
        raise ValueError(
            f"Lookback join changed the row count ({combined.height} -> "
            f"{joined.height})"
        )

    masks: dict[str, pl.Expr] = {}
    for col in PATHWAY_RATE_COLUMNS:
        masks[col] = (
            (pl.col("year") == ZERO_ENCODED_YEAR)
            & (pl.col(col) == 0.0)
            & pl.col(flags[col]).fill_null(False)
        )
        affected = joined.filter(masks[col]).height
        expected = EXPECTED_2021_LOOKBACK_MASKED_CELLS[col]
        if affected != expected:
            raise ValueError(
                f"{ZERO_ENCODED_YEAR} zero-cell lookback mask matched {affected} "
                f"{col} cell(s) with an NA/TFS marker in {LOOKBACK_YEAR}, "
                f"expected {expected} — bronze changed; re-analyze before masking."
            )
        if col in record_masked_columns:
            manifest.record_masked(
                column=col,
                count=affected,
                reason=LOOKBACK_MASK_REASON,
                years=[ZERO_ENCODED_YEAR],
            )
        logger.info(
            "%d zero-cell lookback mask: %s — %d cell(s) NULLed (NA/TFS in the "
            "same column in %d)",
            ZERO_ENCODED_YEAR,
            col,
            affected,
            LOOKBACK_YEAR,
        )

    return joined.with_columns(
        [
            pl.when(masks[c]).then(None).otherwise(pl.col(c)).alias(c)
            for c in PATHWAY_RATE_COLUMNS
        ]
    ).drop(list(flags.values()))

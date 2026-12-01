"""Shared helpers for the ``deportation_data`` transforms.

Every topic in this sub_topic aggregates person-event rows (one row per
arrest, detainer, book-in, stay, removal or court case) into the same gold
shape, described in ``src/etl/immigration/CLAUDE.md`` ("Gold shape"):

- state rows: ``year`` × ``month`` (``all`` + each month) × ``demographic`` ×
  the topic's categoricals as a **full cross product** with ``all`` totals;
- county rows: the same columns with every categorical pinned to ``all``
  (one justified exception per topic), on a **complete 159-county grid**,
  with the domain's disclosure-control rule applied.

The pieces here are the ones that must behave identically across topics:
the FOUO-banner Excel reader, calendar-key derivation, the coverage filter,
the shared recode vocabularies, the cube/grid builders (defined in the
domain module ``src/etl/immigration/_grid.py`` and re-exported here), and —
most importantly — ``suppress_county_cells``, the one implementation of the
small-cell rule and its complementary-suppression follow-ons.

Nothing here reads a specific topic's columns; each transform maps its own
bronze names onto the inputs these helpers expect.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import polars as pl

# The complete-grid helpers live in the domain module (DOL topics use them
# too) and are re-exported here unchanged for the deportation_data transforms.
from src.etl.immigration._grid import ALL
from src.etl.immigration._grid import complete_grid as complete_grid
from src.etl.immigration._grid import cube_aggregate as cube_aggregate
from src.etl.immigration._grid import fill_grid as fill_grid
from src.etl.immigration._grid import georgia_county_fips as georgia_county_fips

logger = logging.getLogger(__name__)

MONTHS: list[str] = [f"{m:02d}" for m in range(1, 13)]
MIN_CELL_SIZE = 5

# Release coverage windows, from each topic's bronze `_provenance.md`. Both
# sources open on a federal fiscal-year boundary, so the first calendar year
# is October–December only; the end date is the release's coverage end.
ICE_COVERAGE: tuple[date, date] = (date(2022, 10, 1), date(2026, 8, 6))
EOIR_COVERAGE: tuple[date, date] = (date(1997, 10, 1), date(2026, 8, 1))


# =============================================================================
# Shared vocabularies
# =============================================================================

# The 22 countries in the top 15 of any source's Georgia distribution across
# the ICE arrests, detention stints/stays and EOIR sources (measured
# 2026-09-06; together they cover 90–97% of Georgia rows in every source).
# Raw labels are upper-cased and stripped before lookup; the sources' differing
# spellings of one country (`CHINA` / `CHINA, PEOPLES REPUBLIC OF`, `KOREA` /
# `SOUTH KOREA`) map to one key. Everything else is `other`; the explicit
# unknown labels are `unknown`. Adding a country is an additive enum change.
CITIZENSHIP_COUNTRIES: dict[str, str] = {
    "MEXICO": "mexico",
    "GUATEMALA": "guatemala",
    "HONDURAS": "honduras",
    "VENEZUELA": "venezuela",
    "EL SALVADOR": "el_salvador",
    "COLOMBIA": "colombia",
    "NICARAGUA": "nicaragua",
    "CUBA": "cuba",
    "HAITI": "haiti",
    "BRAZIL": "brazil",
    "PERU": "peru",
    "INDIA": "india",
    "ECUADOR": "ecuador",
    "DOMINICAN REPUBLIC": "dominican_republic",
    "JAMAICA": "jamaica",
    "CHINA": "china",
    "CHINA, PEOPLES REPUBLIC OF": "china",
    "CHINA, PEOPLE'S REPUBLIC OF": "china",
    "NIGERIA": "nigeria",
    "SENEGAL": "senegal",
    "RUSSIA": "russia",
    "VIETNAM": "vietnam",
    "SOUTH KOREA": "south_korea",
    "KOREA": "south_korea",
    "KOREA, REPUBLIC OF": "south_korea",
    "MAURITANIA": "mauritania",
}
CITIZENSHIP_UNKNOWN_LABELS: frozenset[str] = frozenset(
    {
        "UNKNOWN",
        "UNK",
        "STATELESS",
        # EOIR's spelling of stateless (raised by the eoir_case_outcomes review).
        "STATELESS - ALIEN UNABLE TO NAME A COUNTRY",
        "NO NATIONALITY",
        "UNKNOWN NATIONALITY",
    }
)
CITIZENSHIP_VALUES: list[str] = sorted(set(CITIZENSHIP_COUNTRIES.values())) + [
    "other",
    "unknown",
]

# `1 Convicted Criminal` / `2 Pending Criminal Charges` / `3 Other Immigration
# Violator` — ICE's rank-prefixed criminality labels, identical across the
# arrests, detainers, detention and removals sources.
CRIMINALITY_MAP: dict[str, str] = {
    "1 Convicted Criminal": "convicted_criminal",
    "2 Pending Criminal Charges": "pending_criminal_charges",
    "3 Other Immigration Violator": "other_immigration_violator",
    "3 Other": "other_immigration_violator",
}
CRIMINALITY_VALUES: list[str] = sorted(set(CRIMINALITY_MAP.values()))

# ICE program labels collapsed to the handful that carry meaning for Georgia.
# The two 287(g) labels are DIFFERENT programs (the jail-enforcement model vs
# the task-force model) and stay distinct. Topics extend this map with any
# label the shared list does not carry; an unmapped label blocks the manifest.
ICE_PROGRAM_MAP: dict[str, str] = {
    "ERO Criminal Alien Program": "criminal_alien_program",
    "ERO CAP": "criminal_alien_program",
    "Criminal Alien Program": "criminal_alien_program",
    "287G Program": "287g_program",
    "287g Task Force": "287g_task_force",
    "Fugitive Operations": "fugitive_operations",
    "Border Patrol": "border_patrol",
    "Alternatives to Detention": "alternatives_to_detention",
    "Detained Docket Control": "docket_control",
    "Non-Detained Docket Control": "docket_control",
    "Detention and Deportation": "other",
    "Mobile Criminal Alien Team": "other",
    "Juvenile": "other",
    "Law Enforcement Area Response Units": "other",
    "ERO Criminal Prosecutions": "other",
    "Joint Criminal Alien Response Team": "other",
    "Violent Criminal Alien Section": "other",
    "Homeland Security Investigations": "other",
    "Inspections - Land": "other",
    "Inspections - Air": "other",
    "Inspections - Sea": "other",
    "Default program area for interface records": "other",
    # HSI / intelligence programs seen in the removals file (Georgia: 38, 24,
    # 9, 6 and 4 removals respectively).
    "Intelligence": "other",
    "Non-User Fee Investigations": "other",
    "User Fee Investigations": "other",
    "HSI Criminal Arrest Only": "other",
    "Joint Terrorism Task Force": "other",
}
ICE_PROGRAM_VALUES: list[str] = sorted(set(ICE_PROGRAM_MAP.values()))

# How a detention stint or stay ended (`detention_release_reason` /
# `stay_release_reason`; 28 labels across the two detention sources, measured
# 2026-09-06), collapsed to the outcomes that matter for Georgia. A NULL
# book-out is an event still open at extraction and is published as
# `still_detained` (a real category, not missingness). Shared so the stints
# and stays topics partition identically.
RELEASE_REASON_MAP: dict[str, str] = {
    "Transferred": "transferred",
    "Removed": "removed",
    "Bonded Out - IJ": "released_on_bond",
    "Bonded Out - Field Office": "released_on_bond",
    "Paroled": "paroled",
    "Paroled - Fear Found": "paroled",
    "Paroled - Humanitarian": "paroled",
    "Paroled - Public Benefit": "paroled",
    "Paroled - With Conditions": "paroled",
    "Order of recognizance": "released_on_order",
    "Order of Recognizance - Humanitarian": "released_on_order",
    "Order of supervision": "released_on_order",
    "Order of Supervision - Humanitarian": "released_on_order",
    "Order of Supervision - No SLRRFF": "released_on_order",
    "Order of Supervision - Re-Release": "released_on_order",
    "Voluntary departure": "other",
    "Voluntary Return": "other",
    "Title 42 Return": "other",
    "Relief Granted by IJ": "other",
    "Proceedings Terminated": "other",
    "Court Ordered": "other",
    "Withdrawal": "other",
    "Processing Disposition Changed Locally": "other",
    "U.S. Marshals or other agency (explain in Detention Comments)": "other",
    "ORR - Office of Refugee Resettlement": "other",
    "ORR-Runaway": "other",
    "Died": "other",
    "Escaped": "other",
}
RELEASE_REASON_STILL_DETAINED = "still_detained"
RELEASE_REASON_VALUES: list[str] = sorted(
    set(RELEASE_REASON_MAP.values()) | {RELEASE_REASON_STILL_DETAINED}
)

# DDP's `apprehension_final_program_group`: which agency's program produced the
# arrest that led to detention. NULL (~7% of Georgia stints) is published as
# `unknown` so the partition stays exact.
ARRESTING_AGENCY_GROUP_MAP: dict[str, str] = {"ICE": "ice", "CBP": "cbp"}
ARRESTING_AGENCY_GROUP_UNKNOWN = "unknown"
ARRESTING_AGENCY_GROUP_VALUES: list[str] = ["cbp", "ice", "unknown"]

# ICE's own gender determination. `Unknown` (and NULL) deliberately map to
# nothing: those people count toward the `all` demographic only, because the
# shared demographics dimension has no unknown-gender key.
GENDER_MAP: dict[str, str] = {"Male": "male", "Female": "female"}
DEMOGRAPHIC_VALUES: list[str] = [ALL, "female", "male"]


def citizenship_key_expr(col: str) -> pl.Expr:
    """Map a raw citizenship/nationality label onto the shared vocabulary."""
    raw = pl.col(col).cast(pl.Utf8).str.strip_chars().str.to_uppercase()
    named = raw.replace_strict(CITIZENSHIP_COUNTRIES, default=None)
    return (
        pl.when(raw.is_null() | raw.is_in(list(CITIZENSHIP_UNKNOWN_LABELS)))
        .then(pl.lit("unknown"))
        .when(named.is_not_null())
        .then(named)
        .otherwise(pl.lit("other"))
    )


def effective_map(raw: pl.Series, expr: pl.Expr) -> dict[str, str]:
    """Build the observed ``{raw_value: gold_value}`` map for the manifest.

    ``TransformManifest.record_categorical`` treats any observed bronze value
    missing from ``map_dict`` as unmapped, so a vocabulary with a default
    bucket (`other`) must be recorded as the *effective* per-value map —
    which also makes the `other` bucket auditable in the review.
    """
    col = raw.name or "_raw"
    frame = pl.DataFrame({col: raw.drop_nulls().unique()})
    mapped = frame.with_columns(expr.alias("_gold")).filter(pl.col(col).is_not_null())
    return {str(k): str(v) for k, v in zip(mapped[col], mapped["_gold"], strict=True)}


# =============================================================================
# Reading and calendar keys
# =============================================================================


def read_fouo_workbook(path: Path, sheet_name: str = "Details") -> pl.DataFrame:
    """Read an original-release ICE workbook with the four-row FOUO banner.

    Rows 0–3 are the banner (`ERO LESA Statistical Tracking Unit`, the FOUO
    line, the DDP extract stamp, the fiscal-year title); row 4 is the real
    header and data starts on row 5. ``read_options={"header_row": 4}`` does
    NOT land on it (calamine counts differently), so read headerless, lift
    row 4, and slice. Every column comes back as Utf8 — dates are ISO strings
    (`YYYY-MM-DD HH:MM:SS`) except for the handful of impossible years Excel
    stored as text, which ``parse_datetime`` then NULLs.
    """
    raw = pl.read_excel(
        path,
        sheet_name=sheet_name,
        read_options={"header_row": None},
        infer_schema_length=0,
    )
    header = [str(v) for v in raw.row(4)]
    if len(set(header)) != len(header) or any(h in ("None", "") for h in header):
        raise ValueError(
            f"{path.name}: row 4 does not look like a header: {header[:6]}"
        )
    df = raw.slice(5).rename(dict(zip(raw.columns, header, strict=True)))
    logger.info(
        f"{path.name}: {df.height:,} data rows under banner title {raw.row(3)[0]!r}"
    )
    return df


def parse_datetime(col: str) -> pl.Expr:
    """Parse an ISO `YYYY-MM-DD[ HH:MM:SS]` string column to Date, NULL on failure."""
    s = pl.col(col).cast(pl.Utf8).str.strip_chars()
    return pl.coalesce(
        s.str.to_datetime("%Y-%m-%d %H:%M:%S", strict=False),
        s.str.to_datetime("%Y-%m-%d", strict=False),
    ).dt.date()


# =============================================================================
# Time zones — ICE timestamps are the FACILITY'S LOCAL wall-clock time
# =============================================================================

# DDP types every ICE timestamp column `Datetime(UTC)`, but the values are the
# local wall-clock time where the event was recorded, not UTC. Measured
# 2026-09-23 on the 2026-08-06 release: book-ins in GA, NY, CA and WA (and
# arrests in GA, NY, CA and WA) all trough at raw hours 1-5 and peak at 9-13;
# true UTC would put the Pacific states three hours later than the Eastern ones
# and move Georgia an hour between summer and winter, and neither happens.
# So a Georgia event's face-value date IS its Eastern date, and a UTC -> Eastern
# conversion would be wrong by four to five hours. Gold calendar keys are
# Eastern (America/New_York, EST/EDT): face value for events at Georgia
# facilities, and re-read as the facility's local time then converted to
# Eastern where an event was recorded outside Georgia (a detention stay whose
# first facility is in another state). Date-only sources (detainers, removals,
# EOIR) carry no time and are used as recorded.
EASTERN = "America/New_York"

# Default zone per two-letter state code. Split states take the zone that holds
# most of their ICE detention; the county / facility tables below correct the
# minority zone where a Georgia-relevant facility sits in it.
STATE_TIME_ZONES: dict[str, str] = {
    **dict.fromkeys(
        [
            "CT",
            "DC",
            "DE",
            "GA",
            "IN",
            "KY",
            "MA",
            "MD",
            "ME",
            "MI",
            "NC",
            "NH",
            "NJ",
            "NY",
            "OH",
            "PA",
            "RI",
            "SC",
            "VA",
            "VT",
            "WV",
            "FL",
        ],
        EASTERN,
    ),
    **dict.fromkeys(
        [
            "AL",
            "AR",
            "IA",
            "IL",
            "KS",
            "LA",
            "MN",
            "MO",
            "MS",
            "ND",
            "NE",
            "OK",
            "SD",
            "TN",
            "TX",
            "WI",
        ],
        "America/Chicago",
    ),
    **dict.fromkeys(["CO", "ID", "MT", "NM", "UT", "WY"], "America/Denver"),
    "AZ": "America/Phoenix",  # no daylight saving time
    **dict.fromkeys(["CA", "NV", "OR", "WA"], "America/Los_Angeles"),
    "AK": "America/Anchorage",
    "HI": "Pacific/Honolulu",
    "PR": "America/Puerto_Rico",
    "VI": "America/St_Thomas",
    "GU": "Pacific/Guam",
    "MP": "Pacific/Saipan",
    "CU": EASTERN,  # Guantanamo Bay keeps U.S. Eastern time
}

# (state, county) pairs in a split state's minority zone.
COUNTY_TIME_ZONES: dict[tuple[str, str], str] = {
    ("TX", "El Paso"): "America/Denver",
    ("TX", "Hudspeth"): "America/Denver",
    **{
        ("FL", c): "America/Chicago"
        for c in [
            "Bay",
            "Calhoun",
            "Escambia",
            "Holmes",
            "Jackson",
            "Okaloosa",
            "Santa Rosa",
            "Walton",
            "Washington",
        ]
    },
    **{
        ("TN", c): EASTERN
        for c in [
            "Anderson",
            "Blount",
            "Bradley",
            "Carter",
            "Cocke",
            "Hamblen",
            "Hamilton",
            "Knox",
            "Loudon",
            "McMinn",
            "Monroe",
            "Roane",
            "Sevier",
            "Sullivan",
            "Washington",
        ]
    },
    ("OR", "Malheur"): "America/Denver",
}

# Facilities with no county in the source whose zone differs from their
# state's default (ICE DETLOC -> zone).
FACILITY_TIME_ZONES: dict[str, str] = {
    "KNXHOLD": EASTERN,  # Knoxville hold room
    "CNGHOLD": EASTERN,  # Chattanooga hold room
}


def facility_time_zone(state_col: str, county_col: str, code_col: str) -> pl.Expr:
    """IANA zone of the facility that recorded an event (NULL when unplaceable).

    Precedence: the facility table, then (state, county), then the state
    default. The result is NULL only for a NULL state whose DETLOC is not a
    listed NULL-state Georgia facility (those are Georgia, so Eastern).
    """
    by_state = pl.col(state_col).replace_strict(STATE_TIME_ZONES, default=None)
    by_county = pl.concat_str(
        [pl.col(state_col), pl.col(county_col)], separator="|"
    ).replace_strict(
        {f"{s}|{c}": z for (s, c), z in COUNTY_TIME_ZONES.items()}, default=None
    )
    by_facility = pl.col(code_col).replace_strict(
        {
            **FACILITY_TIME_ZONES,
            **dict.fromkeys(NULL_STATE_GEORGIA_FACILITIES, EASTERN),
        },
        default=None,
    )
    return pl.coalesce(by_facility, by_county, by_state)


def local_to_eastern_date(ts_col: str, zone_col: str) -> pl.Expr:
    """Eastern calendar date of a facility-local wall-clock timestamp.

    ``ts_col`` is an ICE timestamp as DDP ships it (labelled UTC, holding local
    wall-clock time); ``zone_col`` names the facility's IANA zone. The label is
    dropped, the wall-clock time is re-read in the facility's zone, converted
    to Eastern, and its date taken. A NULL zone, or a wall-clock time that does
    not exist in its zone (the spring-forward hour, 2-3 a.m.), falls back to
    the face-value date — at that hour the Eastern date is the same anyway.
    """
    naive = pl.col(ts_col).dt.replace_time_zone(None)
    converted: pl.Expr | None = None
    for zone in sorted(
        set(STATE_TIME_ZONES.values()) | set(COUNTY_TIME_ZONES.values())
    ):
        branch = (
            naive.dt.replace_time_zone(zone, ambiguous="earliest", non_existent="null")
            .dt.convert_time_zone(EASTERN)
            .dt.date()
        )
        cond = pl.col(zone_col) == zone
        converted = (
            pl.when(cond).then(branch)
            if converted is None
            else converted.when(cond).then(branch)
        )
    assert converted is not None
    return pl.coalesce(converted.otherwise(None), naive.dt.date())


# =============================================================================
# Georgia facilities with no state in the DDP detention files
# =============================================================================

# ICE DETLOC -> the Georgia county holding the facility, for the Georgia
# facilities whose `state` AND `county` are NULL in DDP's detention stints file
# (2026-08-06 release: 46 + 2 + 1 book-ins). Screened 2026-09-23 over all 99
# NULL-state facilities nationally — every other one's DETLOC or name places
# it in another state — and over the detainer workbooks, which have no such
# rows. Without this list a `state == 'GA'` filter silently drops them.
NULL_STATE_GEORGIA_FACILITIES: dict[str, str] = {
    "DEKABGA": "DeKalb",  # DeKalb County Jail, Decatur
    "GADRYJM": "Charlton",  # D. Ray James Correctional Facility, Folkston
    "WHITFGA": "Whitfield",  # Whitfield County Jail, Dalton
}


def null_state_georgia_facility(state_col: str, code_col: str) -> pl.Expr:
    """True for a row at a listed Georgia facility whose state is NULL."""
    return pl.col(state_col).is_null() & pl.col(code_col).is_in(
        list(NULL_STATE_GEORGIA_FACILITIES)
    )


def place_null_state_georgia_facilities(
    state_col: str, county_col: str, code_col: str
) -> list[pl.Expr]:
    """Expressions that set state 'GA' (and the listed county) on those rows.

    Apply BEFORE the Georgia filter. Only rows with a NULL state and a listed
    DETLOC change; a NULL county is filled from the list, a present one is kept.
    """
    hit = null_state_georgia_facility(state_col, code_col)
    listed_county = pl.col(code_col).replace_strict(
        NULL_STATE_GEORGIA_FACILITIES, default=None
    )
    return [
        pl.when(hit).then(pl.lit("GA")).otherwise(pl.col(state_col)).alias(state_col),
        pl.when(hit & pl.col(county_col).is_null())
        .then(listed_county)
        .otherwise(pl.col(county_col))
        .alias(county_col),
    ]


def add_calendar_keys(df: pl.DataFrame, date_col: str) -> pl.DataFrame:
    """Add gold ``year`` (Int32) and ``month`` (`'01'`–`'12'`) from a Date column."""
    d = pl.col(date_col).cast(pl.Date)
    return df.with_columns(
        d.dt.year().cast(pl.Int32).alias("year"),
        d.dt.month().cast(pl.Utf8).str.zfill(2).alias("month"),
    )


def filter_to_coverage(
    df: pl.DataFrame,
    date_col: str,
    window: tuple[date, date],
    manifest,  # TransformManifest — untyped to avoid a circular import
    year_col_for_manifest: str | None = None,
) -> pl.DataFrame:
    """Keep rows whose event date lies inside the release's coverage window.

    Rows before the window are the still-open residue of events that began
    earlier (not a series); rows after it cannot be placed in a calendar cell.
    Both drops are recorded on the manifest per year with a stated reason.
    """
    start, end = window
    d = pl.col(date_col).cast(pl.Date)
    missing = df.filter(d.is_null())
    before = df.filter(d < start)
    after = df.filter(d > end)
    kept = df.filter(d.is_between(start, end, closed="both"))

    def _record(part: pl.DataFrame, reason: str) -> None:
        if part.height == 0:
            return
        years = (
            part.select(d.dt.year().alias("_y"))["_y"].fill_null(0).to_list()
            if year_col_for_manifest is None
            else part[year_col_for_manifest].fill_null(0).to_list()
        )
        by_year: dict[int, int] = {}
        for y in years:
            by_year[int(y)] = by_year.get(int(y), 0) + 1
        for y, n in sorted(by_year.items()):
            manifest.record_filtered(y, n, reason)
        logger.warning(f"Dropped {part.height:,} row(s): {reason}")

    _record(missing, f"{date_col} missing or unparseable — no calendar cell")
    _record(before, f"{date_col} before coverage start {start.isoformat()}")
    _record(after, f"{date_col} after coverage end {end.isoformat()}")
    return kept


# =============================================================================
# Time frames for the complete grids (cube_aggregate / complete_grid /
# fill_grid / georgia_county_fips: src/etl/immigration/_grid.py)
# =============================================================================


def state_time_frame(window: tuple[date, date]) -> pl.DataFrame:
    """Every (year, month) cell inside the window, plus a (year, 'all') row per year."""
    start, end = window
    rows: list[tuple[int, str]] = []
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        rows.append((y, f"{m:02d}"))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    for yr in range(start.year, end.year + 1):
        rows.append((yr, ALL))
    return pl.DataFrame(
        {"year": [r[0] for r in rows], "month": [r[1] for r in rows]},
        schema={"year": pl.Int32, "month": pl.Utf8},
    )


def county_time_frame(window: tuple[date, date]) -> pl.DataFrame:
    """One (year, 'all') row per coverage year — county rows are annual."""
    years = list(range(window[0].year, window[1].year + 1))
    return pl.DataFrame(
        {"year": years, "month": [ALL] * len(years)},
        schema={"year": pl.Int32, "month": pl.Utf8},
    )


# =============================================================================
# Disclosure control — the county small-cell rule
# =============================================================================


def null_thin_averages(
    df: pl.DataFrame,
    averages: dict[str, str],
    min_n: int = MIN_CELL_SIZE,
) -> tuple[pl.DataFrame, dict[str, int]]:
    """NULL each average wherever its N is below ``min_n`` — at EVERY grain.

    An average over one to four people is those people's values (a stint
    length, days to a decision), and it is statistical noise besides. State
    rows keep their complete counts; only the averages are withheld. Applied
    before ``suppress_county_cells`` (whose rule 5 then also blanks a county
    average whose N is itself withheld). Returns the frame and the number of
    cells NULLed per average, for the manifest.
    """
    masked: dict[str, int] = {}
    for avg, n_col in averages.items():
        thin = (
            pl.col(avg).is_not_null() & (pl.col(n_col) >= 1) & (pl.col(n_col) < min_n)
        )
        masked[avg] = int(df.select(thin.sum()).item())
        if masked[avg]:
            df = df.with_columns(
                pl.when(thin).then(None).otherwise(pl.col(avg)).alias(avg)
            )
    return df, masked


@dataclass
class SuppressionSummary:
    """What ``suppress_county_cells`` withheld, for the transform log + report."""

    min_cell_size: int
    county_rows: int = 0
    cells_withheld: dict[str, int] = field(default_factory=dict)
    nonzero_cells_withheld: dict[str, int] = field(default_factory=dict)
    secondary_cells: dict[str, int] = field(default_factory=dict)
    people_withheld: dict[str, int] = field(default_factory=dict)
    people_total: dict[str, int] = field(default_factory=dict)

    def share_withheld(self, col: str) -> float:
        total = self.people_total.get(col, 0)
        return (self.people_withheld.get(col, 0) / total) if total else 0.0

    def log(self) -> None:
        for col in self.cells_withheld:
            logger.info(
                f"Disclosure control [{col}]: {self.cells_withheld[col]:,} county "
                f"cells withheld ({self.nonzero_cells_withheld[col]:,} non-zero, "
                f"{self.secondary_cells.get(col, 0):,} secondary), hiding "
                f"{self.people_withheld[col]:,} of {self.people_total[col]:,} "
                f"({self.share_withheld(col):.2%})"
            )

    def record(self, manifest) -> None:
        """Record each column's withheld cells on the manifest as a mask event."""
        for col, n in self.cells_withheld.items():
            manifest.record_masked(
                col,
                n,
                f"disclosure control: county cell below {self.min_cell_size} "
                f"(zero included; {self.secondary_cells.get(col, 0)} complementary) — "
                f"{self.people_withheld[col]:,} of {self.people_total[col]:,} "
                f"({self.share_withheld(col):.2%}) withheld",
            )


def _suppress_one_of_group(
    df: pl.DataFrame,
    col: str,
    group_keys: list[str],
    candidate: pl.Expr,
    total_published: pl.Expr | None,
    residual_gate: pl.Expr | None = None,
) -> tuple[pl.DataFrame, int]:
    """NULL the smallest published candidate in groups whose NULLs are deducible.

    ``candidate`` selects the rows that form the partition (parts, or
    counties). Two gates: without ``residual_gate`` the rule fires where a
    group has exactly ONE NULL among candidates (the geography case — the
    group's total lives outside this frame, so only the single-NULL leak is
    certain); with ``residual_gate`` (the partition case, where the group's
    ``all`` total is in the frame) it fires wherever the gate says the sum of
    the withheld parts is itself disclosive. ``total_published`` additionally
    requires the group's total to be visible. Returns the frame and the
    number of cells NULLed.
    """
    cand_val = pl.when(candidate).then(pl.col(col)).otherwise(None)
    n_null = (candidate & pl.col(col).is_null()).sum().over(group_keys)
    n_cand = candidate.sum().over(group_keys)
    min_val = cand_val.min().over(group_keys)
    gate = (n_cand >= 2) & (n_null >= 1)
    gate = gate & (residual_gate if residual_gate is not None else (n_null == 1))
    if total_published is not None:
        gate = gate & total_published
    is_min = candidate & pl.col(col).is_not_null() & (pl.col(col) == min_val) & gate
    # Break ties deterministically: only the first minimum row in each group.
    first = (is_min.cast(pl.Int64).cum_sum().over(group_keys) == 1) & is_min
    n = int(df.select(first.sum()).item())
    if n:
        df = df.with_columns(
            pl.when(first).then(None).otherwise(pl.col(col)).alias(col)
        )
    return df, n


def suppress_county_cells(
    df: pl.DataFrame,
    *,
    count_cols: list[str],
    derived: dict[str, tuple[str | None, str]] | None = None,
    complements: list[tuple[str, str]] | None = None,
    partition_col: str | None = None,
    detail_level_col: str = "detail_level",
    county_level: str = "county",
    year_col: str = "year",
    county_col: str = "county_fips",
    min_cell_size: int = MIN_CELL_SIZE,
) -> tuple[pl.DataFrame, SuppressionSummary]:
    """Apply the domain's disclosure-control rule to the county rows.

    Rules (state rows are untouched; see ``src/etl/immigration/CLAUDE.md``):

    1. Primary — every count in ``[0, min_cell_size)`` → NULL (zero included,
       so a NULL on the complete grid means "fewer than five, possibly none").
    2. Complement — for each ``derived`` rate ``(numerator, denominator)``,
       and each ``complements`` pair published side by side with no rate
       column, NULL the numerator when ``denominator - numerator`` is in
       ``[1, min_cell_size)``.
    3. Partition — when ``partition_col`` is given, within each
       (year, county) group, NULL the ``all`` total whenever any part is NULL
       (the parts stay). A published total therefore always equals the exact
       sum of its (all published) parts, and a NULL total is consistent with
       every withheld part being zero — nothing about the withheld parts can
       be read from the row.
    4. Geography — within each (year, partition value) where exactly one
       county cell is NULL, NULL the smallest published county cell too (the
       state total sits beside the county file).
    5. Dependents — each ``derived`` column (rate or average) is NULL whenever
       its numerator or denominator is NULL. Denominators of averages must be
       listed in ``count_cols`` so rule 1 hides an average over <5 people.

    Rules 2–4 iterate to a fixed point (a secondary NULL can create a new
    single-NULL group). ``derived`` values are ``(numerator | None,
    denominator)``; use ``None`` for an average's numerator (its sum column).
    """
    derived = derived or {}
    for rate, (num, den) in derived.items():
        if den not in count_cols or (num is not None and num not in count_cols):
            raise ValueError(
                f"derived column {rate!r}: its components must be listed in "
                f"count_cols (got num={num!r}, den={den!r})"
            )
    for num, den in complements or []:
        if num not in count_cols or den not in count_cols:
            raise ValueError(
                f"complement pair ({num!r}, {den!r}): both columns must be listed "
                "in count_cols"
            )
    # Rule 2's (numerator, denominator) pairs: every rate's plus the bare pairs.
    complement_pairs = [
        (num, den) for num, den in derived.values() if num is not None
    ] + list(complements or [])

    is_county = pl.col(detail_level_col) == county_level
    county = df.filter(is_county)
    other = df.filter(~is_county)
    summary = SuppressionSummary(min_cell_size=min_cell_size, county_rows=county.height)
    if county.height == 0:
        return df, summary

    for col in count_cols:
        summary.people_total[col] = int(county[col].fill_null(0).sum())
    before = {col: county[col] for col in count_cols}

    # Rule 1 — primary.
    county = county.with_columns(
        [
            pl.when(pl.col(c).is_not_null() & (pl.col(c) < min_cell_size))
            .then(None)
            .otherwise(pl.col(c))
            .alias(c)
            for c in count_cols
        ]
    )

    # Rules 2–4 to a fixed point.
    secondary = dict.fromkeys(count_cols, 0)
    part_keys = [year_col] + ([partition_col] if partition_col else [])
    for _ in range(10):
        changed = 0
        # Rule 2 — complement of a numerator inside its denominator.
        for num, den in complement_pairs:
            comp = pl.col(den) - pl.col(num)
            hit = (
                pl.col(num).is_not_null()
                & pl.col(den).is_not_null()
                & (comp >= 1)
                & (comp < min_cell_size)
            )
            n = int(county.select(hit.sum()).item())
            if n:
                county = county.with_columns(
                    pl.when(hit).then(None).otherwise(pl.col(num)).alias(num)
                )
                secondary[num] += n
                changed += n
        for col in count_cols:
            # Rule 3 — the county-grain categorical's `all` total is withheld
            # whenever ANY of its parts is withheld. Anything weaker leaks: a
            # published total minus the published parts recovers a lone
            # withheld part exactly (whatever the reason it was withheld), a
            # residual over k withheld parts each <= 4 pins them to >= 1 once
            # it exceeds 4(k-1), and a total withheld only for small residuals
            # is itself the signal that the withheld parts sum to 1-4. With the
            # total gone whenever a part is, a NULL total is consistent with
            # every withheld part being zero, and the published parts — the
            # analytically useful cells (for EOIR the `never_detained`
            # residence-like reading) — stay.
            if partition_col:
                is_total = pl.col(partition_col) == ALL
                any_part_withheld = (~is_total & pl.col(col).is_null()).sum().over(
                    [year_col, county_col]
                ) > 0
                hide_total = is_total & pl.col(col).is_not_null() & any_part_withheld
                n = int(county.select(hide_total.sum()).item())
                if n:
                    county = county.with_columns(
                        pl.when(hide_total).then(None).otherwise(pl.col(col)).alias(col)
                    )
                secondary[col] += n
                changed += n
            # Rule 4 — counties within a year (and part). The candidate must be
            # a full-length expression (a bare literal collapses to a scalar
            # inside the window and the count never reaches 2).
            county, n = _suppress_one_of_group(
                county, col, part_keys, pl.col(year_col).is_not_null(), None
            )
            secondary[col] += n
            changed += n
        if not changed:
            break
    else:  # pragma: no cover - defensive
        logger.warning("suppress_county_cells: secondary suppression did not converge")

    # Rule 5 — dependents.
    for rate, (num, den) in derived.items():
        gate = pl.col(den).is_null()
        if num is not None:
            gate = gate | pl.col(num).is_null()
        county = county.with_columns(
            pl.when(gate).then(None).otherwise(pl.col(rate)).alias(rate)
        )

    for col in count_cols:
        after = county[col]
        newly_null = before[col].is_not_null() & after.is_null()
        summary.cells_withheld[col] = int(newly_null.sum())
        summary.nonzero_cells_withheld[col] = int(
            (newly_null & (before[col] > 0)).sum()
        )
        summary.secondary_cells[col] = secondary[col]
        summary.people_withheld[col] = int(
            before[col].filter(newly_null).fill_null(0).sum()
        )

    out = pl.concat([other, county.select(other.columns)], how="vertical")
    return out, summary

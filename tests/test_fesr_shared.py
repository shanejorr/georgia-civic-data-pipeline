"""Tests for src/etl/education/gosa/_fesr_shared.py — the shared FESR bronze logic.

The school fiscal-year overlap merge is the piece that shipped wrong (the
2026-09 per_pupil_expenditure review, Fix 1): unioning school-code universes
across publications double-counted re-coded schools. These tests pin the
key-universe rule and the §4b sentinel-mask ledgers the same review round
added.
"""

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest

from src.etl.education.gosa import _fesr_shared as shared


class FakeManifest:
    def __init__(self) -> None:
        self.masked: list[tuple[str, int, str, list[int] | None]] = []
        self.filtered: list[tuple[int, int, str]] = []
        self.read_loss_events: list[dict] = []

    def record_masked(self, column, count, reason, years=None):  # noqa: ANN001
        if count > 0:
            self.masked.append((column, int(count), reason, years))

    def record_filtered(self, year, count, reason):  # noqa: ANN001
        if count > 0:
            self.filtered.append((int(year), int(count), reason))


SCHEMA = {**shared.COMBINED_TYPES, "_report_year": pl.Int32}
KEY = ["year", "district_code", "school_code"]


def _school_row(year, report_year, district, school, **facts):  # noqa: ANN001
    row = {c: None for c in SCHEMA}
    row.update(
        year=year,
        _report_year=report_year,
        district_code=district,
        school_code=school,
        detail_level="school",
    )
    row.update(facts)
    return row


# --- _merge_school_overlaps ---------------------------------------------------


def test_merge_school_overlaps_restricts_to_base_publication_keys():
    """Later publications fill gaps on the base year's keys and nothing else."""
    rows = [
        # FY2017 own publication (2017 file): two schools, federal PPE unpublished.
        _school_row(
            2017,
            2017,
            "605",
            "0100",
            total_expenditures=100.0,
            fte_enrollment=10,
            per_pupil_expenditure=10.0,
        ),
        _school_row(
            2017,
            2017,
            "605",
            "0104",
            total_expenditures=50.0,
            fte_enrollment=5,
            per_pupil_expenditure=10.0,
        ),
        # 2018 file's FY2017 back-window: same key with restated dollars (must
        # NOT override) but a federal PPE the 2017 file lacked (must fill).
        _school_row(
            2017,
            2018,
            "605",
            "0100",
            total_expenditures=999.0,
            fte_enrollment=99,
            per_pupil_expenditure=10.0,
            federal_per_pupil_expenditure=4.0,
        ),
        # 2018 file's FY2017 back-window: re-coded restatement of the same
        # money under a new code — carried by the 2019 file too.
        _school_row(
            2017,
            2018,
            "605",
            "0300",
            total_expenditures=60.0,
            fte_enrollment=6,
            per_pupil_expenditure=10.0,
        ),
        _school_row(2017, 2019, "605", "0300", per_pupil_expenditure=10.0),
        # 2018 file lists a school that did not exist in FY2017 (all NULL).
        _school_row(2017, 2018, "605", "0999"),
        # FY2018 own publication.
        _school_row(
            2018,
            2018,
            "605",
            "0100",
            total_expenditures=110.0,
            fte_enrollment=11,
            per_pupil_expenditure=10.0,
        ),
        # FY2019 own publication: 0300 IS a base key here.
        _school_row(
            2019,
            2019,
            "605",
            "0300",
            total_expenditures=70.0,
            fte_enrollment=7,
            per_pupil_expenditure=10.0,
        ),
    ]
    manifest = FakeManifest()

    merged = shared._merge_school_overlaps(pl.DataFrame(rows, schema=SCHEMA), manifest)

    assert merged.columns == shared.COMBINED_COLUMNS
    keys = merged.select(KEY).sort(KEY).rows()
    assert keys == [
        (2017, "605", "0100"),
        (2017, "605", "0104"),
        (2018, "605", "0100"),
        (2019, "605", "0300"),
    ]
    base = merged.filter((pl.col("year") == 2017) & (pl.col("school_code") == "0100"))
    assert base["total_expenditures"].item() == 100.0
    assert base["fte_enrollment"].item() == 10
    assert base["federal_per_pupil_expenditure"].item() == 4.0

    # Ledger counts are bronze ROWS, not keys: 0300 is one restated key but
    # arrives in both the 2018 and 2019 files' FY2017 back-windows (2 rows),
    # so the three reasons sum to the 4 rows the merge removed (8 -> 4).
    assert sorted(manifest.filtered) == sorted(
        [
            (2017, 1, shared.SCHOOL_OVERLAP_MERGED_REASON),
            (2017, 2, shared.SCHOOL_RESTATED_KEY_REASON),
            (2017, 1, shared.SCHOOL_ABSENT_KEY_REASON),
        ]
    )


def test_merge_school_overlaps_single_publication_is_identity():
    rows = [
        _school_row(2020, 2020, "601", "0103", total_expenditures=1.0),
        _school_row(2020, 2020, "601", "0105", total_expenditures=2.0),
    ]
    manifest = FakeManifest()

    merged = shared._merge_school_overlaps(pl.DataFrame(rows, schema=SCHEMA), manifest)

    assert merged.height == 2
    assert manifest.filtered == []


# --- school FESR sentinel masks ---------------------------------------------


def test_record_school_fesr_sentinel_masks_splits_by_class():
    df = pl.DataFrame(
        {"FESR": ["3.5", ".", ".", "Non-Compliant", "Non-Compliant in 2017", None, "4"]}
    )
    manifest = FakeManifest()

    shared._record_school_fesr_sentinel_masks(df, pl.col("FESR"), 2018, manifest)

    assert [(c, n, y) for c, n, _r, y in manifest.masked] == [
        ("fesr_star_rating", 2, [2018]),
        ("fesr_star_rating", 2, [2018]),
    ]
    unrated_reason, non_compliant_reason = (r for _c, _n, r, _y in manifest.masked)
    assert "'.'" in unrated_reason
    assert "Non-Compliant" in non_compliant_reason


def test_record_school_fesr_sentinel_masks_rejects_unknown_status():
    df = pl.DataFrame({"FESR": ["3.5", "N/A"]})

    with pytest.raises(ValueError, match="N/A"):
        shared._record_school_fesr_sentinel_masks(
            df, pl.col("FESR"), 2017, FakeManifest()
        )


# --- FY2021 'Non-Compliant' per-pupil sentinel --------------------------------


def test_school_era_2021_ledgers_non_compliant_ppe_sentinel():
    df = pl.DataFrame(
        {
            "systemid": ["601", "7830629"],
            "schoolid": ["103", "629"],
            "amount": ["1000", None],
            "Federal_Amt": ["100", None],
            "State_Local_Amt": ["900", None],
            "excluded": ["0", None],
            "school_with_cc": ["1200", None],
            "school_with_cc_fed": ["120", None],
            "school_with_cc_state": ["1080", None],
            "k12_enrollment_21": ["100", "127"],
            "weight": ["0.5", None],
            "school_ppe_21": ["12", "Non-Compliant"],
            "school_ppe_fed_21": ["1.2", "Non-Compliant"],
            "school_ppe_sl_21": ["10.8", "Non-Compliant"],
        }
    )
    manifest = FakeManifest()

    (frame,) = shared._school_era_2021(df, manifest)

    flagged = frame.filter(pl.col("district_code") == "7830629")
    assert flagged["school_code"].item() == "0629"
    assert flagged["is_non_compliant"].item() is True
    assert flagged["per_pupil_expenditure"].item() is None
    assert flagged["fte_enrollment"].item() == 127
    assert [(c, n, y) for c, n, _r, y in manifest.masked] == [
        ("per_pupil_expenditure", 1, [2021]),
        ("federal_per_pupil_expenditure", 1, [2021]),
        ("state_local_per_pupil_expenditure", 1, [2021]),
    ]


# --- 2019/2024 school three-year averages (rating topic 2.1.0) ----------------


def _attach(frames, df, rolling_map):  # noqa: ANN001
    return shared._school_attach_report_year_metrics(
        frames,
        report_year=2019,
        df=df,
        fesr_col="FESR",
        fesr_is_string=False,
        manifest=FakeManifest(),
        rolling_map=rolling_map,
    )


def test_school_rolling_overlay_lands_on_report_year_frame_only():
    """PPE_Avg / SS_Avg go onto the publication's own fiscal-year frame; the
    back-window frames keep NULL rolling cells; an unrated school keeps its
    published PPE average with a NULL CCRPI average (Judgment Call 1)."""
    frames = [
        pl.DataFrame([_school_row(2018, 2019, "601", "0103")], schema=SCHEMA),
        pl.DataFrame(
            [
                _school_row(2019, 2019, "601", "0103"),
                _school_row(2019, 2019, "601", "0105"),
            ],
            schema=SCHEMA,
        ),
    ]
    df = pl.DataFrame(
        {
            "_raw_district_code": ["601", "601"],
            "_raw_school_code": ["0103", "0105"],
            "FESR": ["4", None],
            "PPE_Avg": ["9001.15", "12000.5"],
            "SS_Avg": ["80.5", None],
        }
    )

    updated = _attach(frames, df, shared.SCHOOL_ROLLING_MAP)

    by_year = {int(f["year"].head(1).item()): f for f in updated}
    assert by_year[2018]["per_pupil_expenditure_three_year_avg"].to_list() == [None]
    assert by_year[2018]["ccrpi_three_year_avg"].to_list() == [None]
    fy19 = by_year[2019].sort("school_code")
    assert fy19.columns == frames[1].columns
    assert fy19["per_pupil_expenditure_three_year_avg"].to_list() == [
        9001.15,
        12000.5,
    ]
    assert fy19["ccrpi_three_year_avg"].to_list() == [80.5, None]
    assert fy19["fesr_star_rating"].to_list() == [4.0, None]
    assert fy19["is_non_compliant"].to_list() == [None, None]
    assert fy19["per_pupil_expenditure_percentile"].to_list() == [None, None]


def test_school_rolling_overlay_is_opt_in():
    """Without a rolling_map (the 2017/2018 eras) the averages stay NULL."""
    frames = [pl.DataFrame([_school_row(2019, 2019, "601", "0103")], schema=SCHEMA)]
    df = pl.DataFrame(
        {
            "_raw_district_code": ["601"],
            "_raw_school_code": ["0103"],
            "FESR": ["4"],
            "PPE_Avg": ["9001.15"],
            "SS_Avg": ["80.5"],
        }
    )

    (frame,) = _attach(frames, df, None)

    assert frame["fesr_star_rating"].to_list() == [4.0]
    assert frame["per_pupil_expenditure_three_year_avg"].to_list() == [None]
    assert frame["ccrpi_three_year_avg"].to_list() == [None]


def test_school_rolling_overlay_requires_the_mapped_columns():
    frames = [pl.DataFrame([_school_row(2019, 2019, "601", "0103")], schema=SCHEMA)]
    df = pl.DataFrame(
        {"_raw_district_code": ["601"], "_raw_school_code": ["0103"], "FESR": ["4"]}
    )

    with pytest.raises(ValueError, match="PPE_Avg"):
        _attach(frames, df, shared.SCHOOL_ROLLING_MAP)


# --- dropped school PPE_Avg split ledger -----------------------------------------


def test_carried_and_dropped_school_rolling_columns_are_disjoint():
    assert set(shared.SCHOOL_ROLLING_MAP.values()) == {"PPE_Avg", "SS_Avg"}
    assert not set(shared.SCHOOL_ROLLING_MAP.values()) & set(
        shared.SCHOOL_DROPPED_ROLLING_COLUMNS
    )
    assert shared.SCHOOL_ROLLING_METRICS == list(shared.SCHOOL_ROLLING_MAP)
    assert not set(shared.SCHOOL_ROLLING_METRICS) & set(shared.DISTRICT_ONLY_COLUMNS)


def test_record_dropped_school_rolling_columns_ledgers_only_the_split():
    df = pl.DataFrame(
        {
            "PPE_Avg": ["1", "2"],
            "SS_Avg": ["3", None],
            "State_Local_Exp_PPE_Avg": ["0.5", "1"],
            "Federal_Exp_PPE_Avg": ["0.5", None],
        }
    )
    manifest = FakeManifest()

    shared._record_dropped_school_rolling_columns(
        manifest,
        Path("financial_efficiency_star_rating_fesr_school_2019.xls"),
        2019,
        {"raw_rows": 2, "parsed_rows": 2},
        df,
    )

    (event,) = manifest.read_loss_events
    assert event["year"] == 2019
    assert event["lost_rows"] == 0
    assert event["dropped_columns"] == [
        "State_Local_Exp_PPE_Avg",
        "Federal_Exp_PPE_Avg",
    ]
    assert event["dropped_column_non_null_cells"] == {
        "State_Local_Exp_PPE_Avg": 2,
        "Federal_Exp_PPE_Avg": 1,
    }
    assert "PPE_Avg and SS_Avg themselves are carried" in event["note"]


def test_record_dropped_school_rolling_columns_noop_without_split_columns():
    manifest = FakeManifest()

    shared._record_dropped_school_rolling_columns(
        manifest,
        Path("financial_efficiency_star_rating_fesr_school_2017.xlsx"),
        2017,
        {"raw_rows": 1, "parsed_rows": 1},
        pl.DataFrame({"FESR": ["3"], "PPE_Avg": ["1"]}),
    )

    assert manifest.read_loss_events == []

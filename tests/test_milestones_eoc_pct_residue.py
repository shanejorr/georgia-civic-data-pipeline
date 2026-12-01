"""Percent residue snapping in georgia_milestones_end_of_course's metric cast.

The 2015 bronze (Winter 2014 / Spring 2015) stores ``% Proficient Learner &
Above`` as the publisher's unrounded complement ``100 - beginning -
developing``, so a true 0 arrives as a tiny positive float (1.78e-15, shown as
``0.0`` in the workbook). ``_cast_metric_columns`` must snap that residue to 0
from either side of the boundary without touching any real share. Pinned
against hand-built frames shaped like the pandas ``dtype=str`` reads, never
gitignored gold.
"""

from __future__ import annotations

import polars as pl
import pytest

from src.etl.education.georgiainsights.georgia_milestones_end_of_course import (
    transform as t,
)

COL = "pct_proficient_learner_or_above"


def _cast(raw: list[str | None], col: str = COL) -> list[float | None]:
    """Run bronze cell strings (as pandas dtype=str renders them) through the cast."""
    return t._cast_metric_columns(pl.DataFrame({col: raw}, schema={col: pl.Utf8}))[
        col
    ].to_list()


# (% Beginning, % Developing) cells of two traced 2015 rows whose % Proficient
# and % Distinguished are both 0: Winter 2014 system 601 Physical Science
# (N=11) and Spring 2015 school 607/0113 Analytic Geometry (N=61).
TRACED_ROWS = [
    (90.9090909090909, 9.090909090909092),
    (91.80327868852459, 8.19672131147541),
]


@pytest.mark.parametrize(("beginning", "developing"), TRACED_ROWS)
def test_publisher_complement_residue_snaps_to_exact_zero(beginning, developing):
    bronze = 100 - beginning - developing
    assert 0 < bronze < 1e-13  # the publisher's arithmetic really leaves residue
    [out] = _cast([str(bronze)])
    assert out == 0.0


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1.7763568394002505e-15", 0.0),  # positive residue above 0 (2015)
        ("-3.552713678800501e-15", 0.0),  # negative residue below 0
        ("100.00000000000001", 1.0),  # residue above 100
        ("99.99999999999999", 1.0),  # residue below 100
        ("0", 0.0),
        ("100", 1.0),
    ],
)
def test_residue_snaps_from_either_side_of_each_boundary(raw, expected):
    assert _cast([raw]) == [expected]


@pytest.mark.parametrize(
    "raw",
    [
        # One student of the largest num_tested in the topic (143,619).
        str(100 / 143_619),
        # The smallest published nonzero share of this column (1 of 262).
        "0.3816793893129771",
        # Its mirror near 100, and an ordinary mid-range share.
        str(100 - 100 / 143_619),
        "45.51",
        "-0.5",
        "100.5",
    ],
)
def test_values_beyond_residue_are_not_snapped(raw):
    assert _cast([raw]) == [float(raw) / 100.0]


def test_tolerance_is_far_below_any_real_share():
    # A real share is at least 1/num_tested (0-1 scale): keep a 100x margin even
    # at a million testers, far above the topic's largest N (143,619).
    assert t._PCT_CLAMP_TOLERANCE * 100 <= 1 / 1_000_000


def test_nulls_survive_and_non_percent_columns_are_not_snapped():
    assert _cast([None]) == [None]
    assert _cast(["1e-15"], col="scale_score_std_dev") == [1e-15]

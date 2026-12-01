"""Zone levels and grade bands.

A zone row answers one assignment band (``zone_level``) for a run of grades
(``grade_low``..``grade_high``, canonical codes ``pk``, ``k``, ``01``-``12``).

Default bands, used when a source does not say otherwise:

- ``elementary``: ``k``-``05``
- ``middle``: ``06``-``08``
- ``high``: ``09``-``12``

Pre-K is not zoned by default: Georgia Pre-K seats are assigned by lottery or
application, not by attendance zone, so a school whose span starts at ``pk``
gets an elementary row starting at ``k``, and a pre-K-only center gets no zone.
A source that does zone pre-K sets the grades explicitly.

A school whose span crosses a band boundary gets one row per band it serves,
cut to that band: a K-8 school gets ``elementary k-05`` and ``middle 06-08``.
"""

from __future__ import annotations

GRADES: tuple[str, ...] = ("pk", "k", *(f"{i:02d}" for i in range(1, 13)))
LEVELS: tuple[str, ...] = ("elementary", "middle", "high")
LEVEL_BANDS: dict[str, tuple[str, str]] = {
    "elementary": ("k", "05"),
    "middle": ("06", "08"),
    "high": ("09", "12"),
}
ZONED_GRADES: tuple[str, ...] = GRADES[1:]  # k-12


class GradeError(ValueError):
    """Raised for a grade code outside the canonical vocabulary."""


def grade_index(grade: str) -> int:
    try:
        return GRADES.index(grade)
    except ValueError as exc:
        raise GradeError(f"unknown grade {grade!r}; expected one of {GRADES}") from exc


def grades_between(low: str, high: str) -> list[str]:
    """Every canonical grade from ``low`` to ``high`` inclusive."""
    i, j = grade_index(low), grade_index(high)
    if i > j:
        raise GradeError(f"grade range {low}-{high} is reversed")
    return list(GRADES[i : j + 1])


def level_of_grade(grade: str) -> str | None:
    """The default band containing ``grade`` (``None`` for pre-K)."""
    for level, (lo, hi) in LEVEL_BANDS.items():
        if grade_index(lo) <= grade_index(grade) <= grade_index(hi):
            return level
    return None


def split_span(low: str | None, high: str | None) -> list[tuple[str, str, str]]:
    """Cut a school's grade span into ``(level, grade_low, grade_high)`` rows.

    Only zoned grades (``k``-``12``) count; ``[]`` for a pre-K-only or
    grade-less school.
    """
    if low is None or high is None:
        return []
    lo, hi = grade_index(low), grade_index(high)
    rows: list[tuple[str, str, str]] = []
    for level, (band_lo, band_hi) in LEVEL_BANDS.items():
        a = max(lo, grade_index(band_lo))
        b = min(hi, grade_index(band_hi))
        if a <= b:
            rows.append((level, GRADES[a], GRADES[b]))
    return rows


def span_for_level(
    low: str | None, high: str | None, level: str
) -> tuple[str, str] | None:
    """The part of a school's span inside ``level``'s default band, if any."""
    for lvl, a, b in split_span(low, high):
        if lvl == level:
            return a, b
    return None

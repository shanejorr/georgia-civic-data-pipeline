"""Shared constants for the two PEP July 1 population topics.

``census/pep/resident_population`` (state, county, city and town totals) and
``census/pep/resident_population_by_age_sex_race`` (state and county by age,
sex and race) serve the same series: each July 1 from 2000 to 2025 comes from
exactly one Census Bureau estimate series, and the two topics' state and county
totals are identical. This module pins which series serves which years so the
two transforms cannot drift apart.
"""

from __future__ import annotations

from dataclasses import dataclass

GEORGIA_STATE_FIPS = "13"

# The latest postcensal vintage. A new vintage restates 2020 on and replaces
# the 2020s rows of both topics (it never appends).
VINTAGE = 2025


@dataclass(frozen=True)
class Series:
    """One Census estimate series and the July 1 years it serves."""

    key: str
    label: str
    first_year: int
    last_year: int

    @property
    def years(self) -> tuple[int, ...]:
        return tuple(range(self.first_year, self.last_year + 1))


# Each July 1 is served from exactly one series. Where two series overlap
# (July 1, 2010 is in both the 2000s and 2010s files), the later one wins: it
# is the series built to close on the following census.
SERIES: tuple[Series, ...] = (
    Series("intercensal_2000s", "2000-2010 intercensal estimates", 2000, 2009),
    Series("intercensal_2010s", "2010-2020 intercensal estimates", 2010, 2019),
    Series(
        f"vintage_{VINTAGE}", f"Vintage {VINTAGE} postcensal estimates", 2020, VINTAGE
    ),
)

SERVED_YEARS: tuple[int, ...] = tuple(y for s in SERIES for y in s.years)
FIRST_YEAR = SERVED_YEARS[0]
LAST_YEAR = SERVED_YEARS[-1]

# The first sentence of both contracts' limitations. Data Talk grounds on a
# 500-character, sentence-cut prefix of limitations, so each topic leads with
# this, then its own hand-over caveat, before any detail.
OPENING = (
    "Modeled July 1 estimates (Census Bureau, Population Estimates Program), "
    f"not counts; 2020 on is Vintage {VINTAGE}, revised every spring. "
)

# The full series text, after each topic's opening.
SERIES_LIMITATIONS = (
    f"{FIRST_YEAR}-2009 and 2010-2019 are final intercensal estimates; "
    f"2020-{LAST_YEAR} are Vintage {VINTAGE} postcensal estimates, which the "
    "Census Bureau revises every spring (a new vintage replaces every year "
    "from 2020 on, so never mix vintages). Each July 1 comes from one series, "
    "and a series hands over to the next at 2010 and 2020. The new series "
    "starts from its own revision of the census count (the estimates base), "
    "so a figure can step there for reasons other than growth: Tattnall "
    "County goes from 22,994 (2019) to 24,328 (2020) because the Vintage "
    f"{VINTAGE} base (24,285) is above the 2020 Census count (22,842) the "
    "2010s series closes on. "
)

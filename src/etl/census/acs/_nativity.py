"""Shared nativity / citizenship vocabulary for the census/acs immigrant topics.

Eleven ACS 5-year topics carry one or both of the same two axes, and the
serving layer (REST filters, MCP schema enums, Data Explorer breakdowns,
Data Talk's planner) is far more useful when they all spell the values the
same way. This module pins the two enums and their prose once; each
transform maps its own table's variable ids onto them and records the map on
its manifest via ``record_categorical``.

- ``citizenship_status`` — the Census "nativity and citizenship" split.
  Carried (in full or as a subset) by B05002 (nativity, naturalized,
  noncitizen), B08111 (workers), B27020 (health insurance), B17025
  (poverty), B16005 (native vs foreign born only), and the S0501 subject
  table's five columns (labor force, occupation, median household income).
- ``place_of_birth`` — the Census "place of birth" split of the native
  population. Carried by B06009 (educational attainment), B05002, and B06011
  (median individual income; a median per value, so never summed).

The two axes overlap on ``all`` and ``foreign_born`` (the same people) but are
otherwise different partitions of the population: ``citizenship_status``
splits the foreign born by citizenship, ``place_of_birth`` splits the native
born by where they were born. A topic publishes the axis its table carries;
``foreign_born_population`` (B05002) is the one topic that carries both.

**Hierarchy, not partition.** ``citizenship_status`` is hierarchical:
``all = native + foreign_born`` and ``foreign_born = naturalized + noncitizen``.
Summing all five values double-counts. ``place_of_birth`` IS a partition:
``all = born_in_state + born_other_state + native_born_abroad + foreign_born``.
Both facts belong in the topic's ``limitations`` and quality checks.

Finer axes (region or country of birth, language group, English ability,
attainment level, occupation) are pinned per topic — they differ table to
table and are not shared here. Table cell ids are also per topic: every
transform pins its own ids from its structure doc, never from this module.
"""

from __future__ import annotations

# --- citizenship_status -----------------------------------------------------

CITIZENSHIP_STATUS_VALUES: tuple[str, ...] = (
    "all",
    "native",
    "foreign_born",
    "naturalized",
    "noncitizen",
)

# Per-value prose, for enum descriptions and README tables.
CITIZENSHIP_STATUS_PROSE: dict[str, str] = {
    "all": "Total population in the table's universe (native + foreign born).",
    "native": (
        "Native: born in the United States, Puerto Rico, or a U.S. Island "
        "Area, or born abroad to at least one U.S.-citizen parent."
    ),
    "foreign_born": (
        "Foreign born: anyone who was not a U.S. citizen at birth "
        "(naturalized citizens + noncitizens)."
    ),
    "naturalized": "Foreign born who have become U.S. citizens through naturalization.",
    "noncitizen": (
        "Foreign born who are not U.S. citizens: lawful permanent residents, "
        "temporary migrants (students, workers), humanitarian migrants, and "
        "unauthorized migrants alike — the ACS does not ask legal status."
    ),
}

CITIZENSHIP_STATUS_DESCRIPTION: str = (
    "Nativity and citizenship status. Hierarchical, not a partition: all = "
    "native + foreign_born, and foreign_born = naturalized + noncitizen, so "
    "the five values must never be summed. 'all' is the total row. The ACS "
    "asks citizenship, not legal status: noncitizen covers lawful permanent "
    "residents, temporary visa holders, and unauthorized migrants alike."
)

# The S0501 subject table (Selected Characteristics of the Native and
# Foreign-Born Populations) publishes these five columns in every row and
# every vintage 2020-2024; three topics read it (labor_force_by_nativity,
# occupation_by_nativity, median_household_income_by_nativity). Verified
# against each vintage's groups/S0501.json on 2026-09-23 by the median
# downloader's label check (C03 is spelled "Foreign born" before 2023 and
# "Foreign-born" from 2023; same column).
S0501_COLUMN_TO_CITIZENSHIP_STATUS: dict[str, str] = {
    "C01": "all",
    "C02": "native",
    "C03": "foreign_born",
    "C04": "naturalized",
    "C05": "noncitizen",
}

# --- place_of_birth ---------------------------------------------------------

PLACE_OF_BIRTH_VALUES: tuple[str, ...] = (
    "all",
    "born_in_state",
    "born_other_state",
    "native_born_abroad",
    "foreign_born",
)

PLACE_OF_BIRTH_PROSE: dict[str, str] = {
    "all": "Total population in the table's universe.",
    "born_in_state": "Native, born in Georgia (the state of residence).",
    "born_other_state": "Native, born in another U.S. state.",
    "native_born_abroad": (
        "Native, born outside the United States: in Puerto Rico or a U.S. "
        "Island Area, or abroad to at least one U.S.-citizen parent."
    ),
    "foreign_born": (
        "Foreign born: anyone who was not a U.S. citizen at birth "
        "(naturalized citizens + noncitizens)."
    ),
}

PLACE_OF_BIRTH_DESCRIPTION: str = (
    "Place of birth. A partition of the total: all = born_in_state + "
    "born_other_state + native_born_abroad + foreign_born (the first three "
    "together are the native population). 'all' is the total row. 'Born in "
    "state' means born in Georgia, the state of residence."
)


# --- contract declarations (write_data_dictionary) ------------------------

#: ``non_additive`` entry for every topic carrying the full five-value
#: ``citizenship_status`` hierarchy (B05002, B08111, B27020, B17025, S0501).
#: A topic whose table publishes only all/native/foreign_born (B16005) is a
#: partition and must not declare it.
CITIZENSHIP_STATUS_NON_ADDITIVE: dict[str, str] = {
    "column": "citizenship_status",
    "reason": (
        "citizenship_status is a hierarchy, not a partition: foreign_born is "
        "naturalized plus noncitizen, and all is native plus foreign_born, so "
        "adding its values counts the foreign-born twice."
    ),
}

#: The native values of ``place_of_birth``: everyone in them is a U.S.
#: citizen by birth (born in a U.S. state, Puerto Rico, a U.S. Island Area,
#: or abroad to a U.S.-citizen parent), which the Census calls native.
NATIVE_PLACE_OF_BIRTH_VALUES: tuple[str, ...] = (
    "born_in_state",
    "born_other_state",
    "native_born_abroad",
)

#: Why a native birthplace implies citizenship_status native (value_implications
#: reason; quoted to Data Talk's narrator).
NATIVE_BIRTHPLACE_REASON: str = (
    "Everyone born in a U.S. state, Puerto Rico, or a U.S. Island Area, or "
    "born abroad to a U.S.-citizen parent, is a U.S. citizen by birth, so "
    "the Census counts them all as native-born, never as naturalized or "
    "noncitizen."
)


def native_birthplace_implication(column: str, values: tuple[str, ...]) -> dict:
    """``value_implications`` entry: ``column`` in ``values`` (native
    birthplaces) implies ``citizenship_status`` native and excludes the
    foreign-born values."""
    return {
        "when": {column: list(values)},
        "implies": {"citizenship_status": "native"},
        "excludes": {
            "citizenship_status": ["foreign_born", "naturalized", "noncitizen"]
        },
        "reason": NATIVE_BIRTHPLACE_REASON,
    }


def check_vocabulary(values: tuple[str, ...], prose: dict[str, str]) -> None:
    """Assert an enum and its prose agree (used by the tests; cheap at import)."""
    if tuple(prose) != values:
        raise ValueError(
            f"nativity vocabulary drift: values {values} vs prose keys {tuple(prose)}"
        )
    if values[0] != "all":
        raise ValueError("the total value must come first and be spelled 'all'")


check_vocabulary(CITIZENSHIP_STATUS_VALUES, CITIZENSHIP_STATUS_PROSE)
check_vocabulary(PLACE_OF_BIRTH_VALUES, PLACE_OF_BIRTH_PROSE)

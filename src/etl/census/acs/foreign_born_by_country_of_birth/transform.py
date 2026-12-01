"""Transform ACS B05006 bronze into the foreign_born_by_country_of_birth gold table.

One row per year x geography x region_of_birth x sub_region_of_birth x
country_of_birth x country_of_birth_detail with ``population_count`` (key
metric - a headcount topic) and its 90 percent MOE sibling, at four detail
levels: state / county / district / tract. Every served row is ONE published
B05006 cell, estimate and margin as published - nothing is summed or derived.
Measure-family verdict (structure doc): SINGLE TOPIC - every cell counts the
residing foreign-born population; the subtotals are its subset hierarchy and
the MOE its same-event uncertainty variant. This is the country-level detail
of the sibling ``foreign_born_population`` (B05002).

Two eras, joined on the LABEL (the design decision this module must get right)
-----------------------------------------------------------------------------

The cell list changes in vintage 2022: 168 cells (2020-2021) -> 178 cells
(2022-2024). Ten countries were added and every id from ``_059E`` on was
renumbered (India is ``_059E`` then ``_060E``; Mexico ``_150E`` then
``_160E``). Each vintage is therefore read with its own era's pinned
id -> label map (``LABEL_BY_CELL_2020`` / ``LABEL_BY_CELL_2022`` from this
folder's ``download.py``) and every categorical is keyed on the label, never
the id. The era is detected by column signature (``detect_era_by_columns``:
``B05006_178E`` exists only in the 2022 era) and cross-checked against the
download's pinned vintage -> era map - a disagreement hard-fails. Each era's
full cell list hard-fails via ``_acs.require_columns`` when a pinned column is
missing, and an UNEXPECTED ``B05006_*`` column hard-fails too (rename coverage
in both directions). The only relabel, "Burma" -> "Burma (Myanmar)", is
normalised to the 2022 wording before mapping.

The hierarchy -> four categoricals
----------------------------------

B05006 is a tree (total -> region -> sub-region -> country -> country part),
not a flat partition. It is served on four categoricals, each with an 'all'
total, placed so that only 'all' rows overlap and the default all-'all' pins
of the serving layer land on complete breakdowns:

- ``region_of_birth`` (the other three pinned to 'all'): the six regions of
  the sibling ``foreign_born_population`` contract - europe, asia, africa,
  oceania, latin_america, northern_america - which partition the total
  exactly. B05006 nests Latin America and Northern America under an
  ``Americas:`` subtotal (cell ``_138E`` / ``_129E``); to match the sibling
  the two are served as regions, and the Americas subtotal has no clean place
  (a seventh region value would break the partition, and there is no level
  above region) so it is NOT served - it is exactly latin_america +
  northern_america. The dropped cell is recorded per vintage via
  ``manifest.record_filtered``.
- ``sub_region_of_birth`` (region pinned, country 'all'): the 17 Census
  sub-region subtotals (Northern Europe ... South America) served as
  (region, sub_region, 'all', 'all') rows. Countries are NOT keyed by their
  sub-region: every country row carries sub_region_of_birth = 'all', so
  region + country alone reach every country under the default 'all' pin, and
  the leaves published directly under a region (europe_nec, asia_nec,
  africa_nec; Oceania's fiji, marshall_islands, micronesia, oceania_nec;
  northern_america's canada and other_northern_america - it has no
  sub-regions) need no invented sub-region value. Consequence: the sub-regions
  of a region sum to at most the region; they plus the direct leaves sum to it
  exactly (authored check). Country -> sub-region membership is not in the
  row; it follows the B05006 layout and is enforced by a quality check that
  every sub-region subtotal equals the sum of its member countries.
- ``country_of_birth`` (region pinned, sub_region 'all', detail 'all'): every
  depth-3 entry of the table, countries AND the residual buckets (``other_*``,
  ``*_nec``, ``west_indies``) - 146 values from 2022, 136 before. The values
  of one region partition it exactly. The two country entries that are
  themselves Census subtotals, ``united_kingdom`` (inc. Crown Dependencies)
  and ``china`` (incl. Hong Kong and Taiwan), are served as their published
  subtotals here, so a region's country list never double-counts them.
- ``country_of_birth_detail`` (country pinned): the depth-4 cells, served
  under their parent country - united_kingdom's three parts and china's three
  parts (exact partitions of the parent), and portugal's ``azores_islands``.

**Azores (a separate mechanism, chosen over a nested country value).** The
Azores cell ``_025E`` is a subset of Portugal ``_024E`` (indented under it with
no "other Portugal" sibling). Serving it as a nested ``country_of_birth``
value would make that column double-count Portugal's Azoreans whenever a
consumer ranks or sums countries; putting it on the detail axis under
portugal keeps ``country_of_birth`` mutually exclusive and confines the one
non-partition to a documented place: portugal's only detail row is a subset,
so the detail rows under portugal never sum to portugal (authored as a <=
check, excluded from the partition checks). The same axis carries the UK and
China parts so those parent subtotals keep their published margins without
double-counting.

**Naming hazards (explicit slugs, ``SLUG_OVERRIDES``).** The country Georgia
(``_082E``, Western Asia) is ``georgia_country``, never bare ``georgia``;
"Burma" / "Burma (Myanmar)" -> ``burma_myanmar``; "Korea" -> ``korea``
(undivided); "Czechoslovakia (includes Czech Republic and Slovakia)" ->
``czechoslovakia``; "United Kingdom (inc. Crown Dependencies)" ->
``united_kingdom`` with parts ``united_kingdom_excluding_england_and_scotland``
/ ``england`` / ``scotland``; "China:" -> ``china`` with parts
``china_excluding_hong_kong_and_taiwan`` / ``hong_kong`` / ``taiwan``;
"West Indies" -> ``west_indies`` (a residual, not a country); "North Macedonia
(Macedonia)" -> ``north_macedonia``; "Democratic Republic of Congo (Zaire)" ->
``democratic_republic_of_congo``; "Australia and New Zealand Subregion" ->
``australia_and_new_zealand`` (its residual ``other_australia_and_new_zealand``);
"X, n.e.c." -> ``x_nec``. Every other label slugs mechanically (lowercase,
non-alphanumerics -> ``_``).

**The 2022 era break.** The ten added countries (bhutan, azerbaijan,
georgia_country, united_arab_emirates, tanzania, algeria, ivory_coast, togo,
marshall_islands, st_lucia) exist from 2022 only (authored check), and the
residual buckets they were carved from (other_south_central_asia,
other_western_asia, other_eastern_africa, other_northern_africa,
other_western_africa, oceania_nec, other_caribbean) are not comparable
across 2021 -> 2022. marshall_islands came out of oceania_nec (Census U.S.
and Hawaii 2021 -> 2022: Oceania n.e.c. fell as Marshall Islands appeared
while Micronesia held steady), so micronesia - the Federated States of
Micronesia, a country - continues unbroken. Both are stated in
``limitations``; a residual is never summed with a later split-out country.
Region and sub-region subtotals are unaffected (each added country stayed in
its sub-region).

**Born at sea.** The universe is the foreign-born population EXCLUDING people
born at sea, so the total (``_001E``) partitions exactly into the regions. It
equals B05002's foreign-born count (``_013E``, sibling topic) in 2020-2022 and
is smaller by the born-at-sea count from 2023 (32 / 29 persons, one Cobb
tract and its county / district / state parents). The transform compares
each geography against the sibling's bronze (when present) with ``<=``,
hard-fails only on a B05006 total ABOVE the B05002 foreign-born count, and
records the per-(vintage, level) gap on the manifest for the review.

Conventions (src/etl/census/CLAUDE.md + bronze-data-structure.md):

- ``year`` = ACS vintage END year from the filename.
- Each (vintage, level) is split across 7 (2020-2021) or 8 (2022-2024) request
  batches that repeat NAME and the geography columns; batches are joined 1:1
  on the geography components (never by row position) and a lost row or NAME
  mismatch hard-fails.
- Metric casts use ``strict=True`` deliberately (verified all-numeric source;
  a non-numeric cell is schema drift, not suppression).
- B05006 publishes NO annotation sentinels in vintages 2020-2024 (structure
  doc scan). ``_acs.null_sentinels`` still runs on the raw cells so a future
  sentinel is NULLed and recorded; a NULL estimate or margin then fails the
  ``no_null_estimates_or_margins`` check on purpose (it must be looked at).
  A NULL margin beside a present estimate would be a controlled estimate.
- ``population_count_moe`` is Int64: every served margin is a published
  integer (no derived margins in this topic).
- District rows: Census SDU codes map to standard-district ``district_code``
  (180 of 182; Fort Stewart (00003) + the "Remainder of Georgia" pseudo-entry
  (99999) are dropped and documented).
- Dedup tie-break: moot (a pinned pull yields exactly one row per key; the
  collision guard proves it); ``sort_col="population_count"`` keeps the
  decision explicit.

Quality checks (``QUALITY_CHECKS``): regions partition the total; countries
partition their region; each sub-region equals the sum of its member
countries; sub-regions plus direct leaves equal the region; the UK and China
details partition their parent; azores_islands <= portugal; the sparse-axis
design and one-parent nesting; the ten added countries absent before 2022;
the per-era row count per geography; no NULL estimate or margin; county and
tract additivity to the state; at most one geography FK per row.

Usage:
    uv run python -m src.etl.census.acs.foreign_born_by_country_of_birth.transform
"""

from __future__ import annotations

import logging
import re
from pathlib import Path

import polars as pl

from src.etl.census.acs import _acs
from src.etl.census.acs.foreign_born_by_country_of_birth.download import (
    ERA_BY_VINTAGE,
    LABEL_BY_CELL_2020,
    LABEL_BY_CELL_2022,
)
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import (
    CENSUS_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    detect_era_by_columns,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    CENSUS_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

TOPIC = "foreign_born_by_country_of_birth"
BRONZE_DIR = Path("data/bronze/census/acs/foreign_born_by_country_of_birth")
GOLD_DIR = Path("data/gold/census/foreign_born_by_country_of_birth")
# Cross-check only (never a gold input): B05002_013E, the sibling topic's
# foreign-born count, bounds this topic's total from above (born at sea).
SIBLING_BRONZE_DIR = Path("data/bronze/census/acs/foreign_born_population")
SIBLING_FOREIGN_BORN = "B05002_013E"

FILE_RE = re.compile(r"^acs5_(?P<vintage>\d{4})_(?P<level>[a-z]+)_b\d+\.json$")

STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    "region_of_birth",
    "sub_region_of_birth",
    "country_of_birth",
    "country_of_birth_detail",
    "population_count",
    "population_count_moe",
    "detail_level",
]

TARGET_TYPES = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "district_code": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "region_of_birth": pl.Utf8,
    "sub_region_of_birth": pl.Utf8,
    "country_of_birth": pl.Utf8,
    "country_of_birth_detail": pl.Utf8,
    "population_count": pl.Int64,
    # Int64: every served margin is a published integer (nothing is derived).
    "population_count_moe": pl.Int64,
    "detail_level": pl.Utf8,
}

METRIC_COLUMNS = ["population_count", "population_count_moe"]
CATEGORICAL_COLUMNS = [
    "region_of_birth",
    "sub_region_of_birth",
    "country_of_birth",
    "country_of_birth_detail",
]
NATURAL_KEYS = [
    "year",
    "county_fips",
    "district_code",
    "tract_geoid",
    *CATEGORICAL_COLUMNS,
]
DEDUP_KEYS = {
    level: keys + CATEGORICAL_COLUMNS for level, keys in _acs.GEO_KEYS_BY_DETAIL.items()
}

# --- Eras --------------------------------------------------------------------

# Era -> the pinned id -> label map. Detection is by column signature
# (most specific first: the 2022 era has cells up to _178, 2020 up to _168).
ERA_LABELS: dict[str, dict[str, str]] = {
    "era_2022": LABEL_BY_CELL_2022,
    "era_2020": LABEL_BY_CELL_2020,
}
ERA_SIGNATURES: dict[str, list[str]] = {
    "era_2022": ["B05006_178E", "B05006_178M"],
    "era_2020": ["B05006_168E", "B05006_168M"],
}
ERA_VARIABLES: dict[str, tuple[str, ...]] = {
    era: tuple(f"{cell}{suffix}" for cell in labels for suffix in ("E", "M"))
    for era, labels in ERA_LABELS.items()
}
# First vintage of the 2022 era, from the download's pinned vintage -> era map.
FIRST_2022_ERA_VINTAGE = min(
    v for v, labels in ERA_BY_VINTAGE.items() if labels is LABEL_BY_CELL_2022
)

# The one relabel between eras - same country, normalised to the 2022 wording
# so both eras key on one label.
LABEL_NORMALIZATION = {
    "Total:!!Asia:!!South Eastern Asia:!!Burma": (
        "Total:!!Asia:!!South Eastern Asia:!!Burma (Myanmar)"
    ),
}
# B05006's Americas subtotal: not served (see module docstring).
AMERICAS_LABEL = "Total:!!Americas:"

_ERA_2020_NORMALIZED = {
    LABEL_NORMALIZATION.get(v, v) for v in LABEL_BY_CELL_2020.values()
}
_ADDED_2022_LABELS = set(LABEL_BY_CELL_2022.values()) - _ERA_2020_NORMALIZED
# Guard: after the Burma relabel the 2020 labels are a strict subset of 2022's
# and exactly ten labels were added - anything else means re-pinned eras.
assert _ERA_2020_NORMALIZED < set(LABEL_BY_CELL_2022.values())
assert len(_ADDED_2022_LABELS) == 10, sorted(_ADDED_2022_LABELS)

# --- Label -> categorical values ---------------------------------------------

ALL = "all"

# Region slugs, aligned with foreign_born_population's region_of_birth enum.
# B05006 nests Latin America / Northern America under "Americas:"; the parser
# promotes them to the region level.
REGION_SLUGS = {
    "Europe": "europe",
    "Asia": "asia",
    "Africa": "africa",
    "Oceania": "oceania",
    "Latin America": "latin_america",
    "Northern America": "northern_america",
}
REGION_OF_BIRTH_VALUES: tuple[str, ...] = (ALL, *REGION_SLUGS.values())

# Explicit slugs for the naming hazards (documented in the module docstring);
# every other label segment slugs mechanically via _slug().
SLUG_OVERRIDES = {
    # The nation of Georgia (Western Asia) - never collide with the U.S. state.
    "Georgia": "georgia_country",
    "United Kingdom (inc. Crown Dependencies)": "united_kingdom",
    "Czechoslovakia (includes Czech Republic and Slovakia)": "czechoslovakia",
    "North Macedonia (Macedonia)": "north_macedonia",
    "Democratic Republic of Congo (Zaire)": "democratic_republic_of_congo",
    "Australia and New Zealand Subregion": "australia_and_new_zealand",
    "Other Australian and New Zealand Subregion": "other_australia_and_new_zealand",
}

_SLUG_RE = re.compile(r"^[a-z][a-z0-9_]*$")


def _slug(segment: str) -> str:
    """snake_case slug for one label segment (trailing ':' already stripped)."""
    if segment in SLUG_OVERRIDES:
        return SLUG_OVERRIDES[segment]
    slug = re.sub(r"[^a-z0-9]+", "_", segment.replace("n.e.c.", "nec").lower())
    return slug.strip("_")


def _classify(label: str) -> tuple[str, str, str, str] | None:
    """Label path -> (region, sub_region, country, detail); None = not served.

    Depth after "Total:" (Americas' Latin/Northern America promoted to the
    region level): [] total; [R:] region; [R:, S:] sub-region subtotal;
    [R:, X] country directly under the region; [R:, S:, C] country (C may be
    a subtotal, "United Kingdom ...:" / "China:"); [R:, S:, C, D] detail
    under country C (UK / China parts, Portugal's Azores).
    """
    parts = label.split("!!")
    if parts[0] != "Total:":
        raise ValueError(f"unexpected B05006 label root: {label!r}")
    path = parts[1:]
    if not path:
        return (ALL, ALL, ALL, ALL)
    if path[0] == "Americas:":
        if len(path) == 1:
            return None
        path = path[1:]
    region = REGION_SLUGS[path[0].removesuffix(":")]
    rest = path[1:]
    if not rest:
        return (region, ALL, ALL, ALL)
    if len(rest) == 1:
        if rest[0].endswith(":"):
            return (region, _slug(rest[0][:-1]), ALL, ALL)
        return (region, ALL, _slug(rest[0]), ALL)
    if not rest[0].endswith(":"):
        raise ValueError(f"country below a non-subtotal: {label!r}")
    country = _slug(rest[1].removesuffix(":"))
    if len(rest) == 2:
        return (region, ALL, country, ALL)
    if len(rest) == 3:
        return (region, ALL, country, _slug(rest[2]))
    raise ValueError(f"unexpected B05006 label depth: {label!r}")


def _sub_region_of(label: str) -> str | None:
    """Sub-region slug of a country-level label, or None (direct leaf / other)."""
    rest = label.split("!!")[1:]
    if rest and rest[0] == "Americas:":
        rest = rest[1:]
    rest = rest[1:]
    if len(rest) >= 2 and rest[0].endswith(":"):
        return _slug(rest[0][:-1])
    return None


# Served-row axes per label (2022 labels are the superset once Burma is
# normalised). Table order is preserved, so enums follow the Census layout.
AXES_BY_LABEL: dict[str, tuple[str, str, str, str]] = {}
for _label in LABEL_BY_CELL_2022.values():
    _axes = _classify(_label)
    if _axes is not None:
        AXES_BY_LABEL[_label] = _axes
assert len(set(AXES_BY_LABEL.values())) == len(AXES_BY_LABEL), "axis tuples collide"


def _values(position: int) -> tuple[str, ...]:
    """Distinct values of one axis in Census table order, 'all' first."""
    seen = dict.fromkeys(a[position] for a in AXES_BY_LABEL.values())
    seen.pop(ALL, None)
    return (ALL, *seen)


SUB_REGION_OF_BIRTH_VALUES = _values(1)
COUNTRY_OF_BIRTH_VALUES = _values(2)
COUNTRY_OF_BIRTH_DETAIL_VALUES = _values(3)

assert _values(0) == REGION_OF_BIRTH_VALUES, _values(0)
assert len(SUB_REGION_OF_BIRTH_VALUES) == 1 + 17
assert len(COUNTRY_OF_BIRTH_VALUES) == 1 + 146
assert len(COUNTRY_OF_BIRTH_DETAIL_VALUES) == 1 + 7
for _v in (
    *SUB_REGION_OF_BIRTH_VALUES,
    *COUNTRY_OF_BIRTH_VALUES,
    *COUNTRY_OF_BIRTH_DETAIL_VALUES,
):
    assert _SLUG_RE.match(_v), _v
    # The U.S. state must never appear as a birthplace value.
    assert _v != "georgia", "bare 'georgia' slug"

# Country -> its sub-region (countries inside a sub-region) and region ->
# countries published directly under it; drive the membership checks.
SUB_REGION_OF_COUNTRY: dict[str, str] = {}
DIRECT_COUNTRIES_BY_REGION: dict[str, list[str]] = {}
for _label, (_r, _s, _c, _d) in AXES_BY_LABEL.items():
    if _c == ALL or _d != ALL:
        continue
    _sub = _sub_region_of(_label)
    if _sub is None:
        DIRECT_COUNTRIES_BY_REGION.setdefault(_r, []).append(_c)
    else:
        SUB_REGION_OF_COUNTRY[_c] = _sub
assert set(SUB_REGION_OF_COUNTRY.values()) == set(SUB_REGION_OF_BIRTH_VALUES[1:])
DIRECT_COUNTRIES = tuple(c for cs in DIRECT_COUNTRIES_BY_REGION.values() for c in cs)

# Detail -> its parent country. UK and China details partition the parent;
# Portugal's only detail (Azores) is a subset of it.
DETAIL_PARENT: dict[str, str] = {
    d: c for (_r, _s, c, d) in AXES_BY_LABEL.values() if d != ALL
}
PARTITIONED_PARENTS = ("united_kingdom", "china")
SUBSET_DETAIL = ("portugal", "azores_islands")
assert set(DETAIL_PARENT.values()) == {*PARTITIONED_PARENTS, SUBSET_DETAIL[0]}
assert DETAIL_PARENT[SUBSET_DETAIL[1]] == SUBSET_DETAIL[0]

# The ten countries first tabulated in vintage 2022, and the residual buckets
# that held them before (structure doc table) - non-comparable across the
# boundary. The added set is derived from the pinned labels and asserted
# against the documented list.
ADDED_2022_COUNTRIES = tuple(
    AXES_BY_LABEL[lab][2]
    for lab in LABEL_BY_CELL_2022.values()
    if lab in _ADDED_2022_LABELS
)
assert set(ADDED_2022_COUNTRIES) == {
    "bhutan",
    "azerbaijan",
    "georgia_country",
    "united_arab_emirates",
    "tanzania",
    "algeria",
    "ivory_coast",
    "togo",
    "marshall_islands",
    "st_lucia",
}, ADDED_2022_COUNTRIES
NON_COMPARABLE_RESIDUALS = (
    "other_south_central_asia",
    "other_western_asia",
    "other_eastern_africa",
    "other_northern_africa",
    "other_western_africa",
    "oceania_nec",
    "other_caribbean",
)
assert set(NON_COMPARABLE_RESIDUALS) <= set(COUNTRY_OF_BIRTH_VALUES)


def _source_key(cell: str, label: str) -> str:
    """Manifest bronze key for one served cell: "B05006_060|<raw label>".

    Cell ids are reused across eras for different countries, so the id alone
    would collide when the manifest merges the two eras' maps; id + raw label
    is unique and shows the Burma normalisation in ``map_used``.
    """
    return f"{cell}|{label}"


def _era_axis_maps(era: str) -> dict[str, dict[str, str]]:
    """Per axis: manifest bronze key -> value for every served cell of an era."""
    maps: dict[str, dict[str, str]] = {col: {} for col in CATEGORICAL_COLUMNS}
    for cell, label in ERA_LABELS[era].items():
        if label == AMERICAS_LABEL:
            continue
        axes = AXES_BY_LABEL[LABEL_NORMALIZATION.get(label, label)]
        for col, value in zip(CATEGORICAL_COLUMNS, axes):
            maps[col][_source_key(cell, label)] = value
    return maps


ERA_AXIS_MAPS = {era: _era_axis_maps(era) for era in ERA_LABELS}
ERA_AMERICAS_KEY = {
    era: next(_source_key(c, lab) for c, lab in labels.items() if lab == AMERICAS_LABEL)
    for era, labels in ERA_LABELS.items()
}
# Served rows per geography: every pinned cell except the Americas subtotal.
ROWS_PER_GEOGRAPHY = {era: len(labels) - 1 for era, labels in ERA_LABELS.items()}
assert ROWS_PER_GEOGRAPHY == {"era_2022": 177, "era_2020": 167}

# --- Quality checks ------------------------------------------------------------

_GEO = "year, county_fips, district_code, tract_geoid"
_CAT = ", ".join(CATEGORICAL_COLUMNS)


def _sql_list(values: tuple[str, ...] | list[str]) -> str:
    return ", ".join(f"'{v}'" for v in values)


_MEMBERSHIP_VALUES = ", ".join(
    f"('{c}', '{s}')" for c, s in SUB_REGION_OF_COUNTRY.items()
)
_DETAIL_PAIRS = _sql_list([f"{p}/{d}" for d, p in DETAIL_PARENT.items()])

QUALITY_CHECKS = [
    {
        "name": "regions_partition_the_total",
        "description": (
            "At sub_region_of_birth = country_of_birth = country_of_birth_detail "
            "= 'all', the six region_of_birth counts sum exactly to the 'all' "
            "total per year x geography (the universe excludes people born at "
            "sea, so the partition is exact; B05006's Americas subtotal is "
            "served as latin_america + northern_america). NULL-guarded."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN region_of_birth = 'all' THEN population_count END)"
            "      AS total,"
            "    SUM(CASE WHEN region_of_birth <> 'all' THEN population_count END)"
            "      AS parts,"
            "    COUNT(CASE WHEN region_of_birth <> 'all'"
            "          AND population_count IS NULL THEN 1 END) AS null_parts,"
            "    COUNT(CASE WHEN region_of_birth <> 'all' THEN 1 END) AS n_parts"
            "  FROM {object}"
            "  WHERE sub_region_of_birth = 'all' AND country_of_birth = 'all'"
            "    AND country_of_birth_detail = 'all'"
            f"  GROUP BY {_GEO}"
            f") WHERE total IS NOT NULL AND null_parts = 0"
            f"  AND n_parts = {len(REGION_OF_BIRTH_VALUES) - 1} AND parts <> total"
        ),
        "mustBe": 0,
    },
    {
        "name": "countries_partition_their_region",
        "description": (
            "At sub_region_of_birth = country_of_birth_detail = 'all', the "
            "country_of_birth values of one region (countries plus the other_* "
            "/ *_nec / west_indies residuals; united_kingdom and china as their "
            "published subtotals) sum exactly to the region's 'all' row per "
            "year x geography x region. NULL-guarded, no tolerance."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, region_of_birth,"
            "    MAX(CASE WHEN country_of_birth = 'all' THEN population_count END)"
            "      AS total,"
            "    SUM(CASE WHEN country_of_birth <> 'all' THEN population_count END)"
            "      AS parts,"
            "    COUNT(CASE WHEN country_of_birth <> 'all'"
            "          AND population_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  WHERE region_of_birth <> 'all' AND sub_region_of_birth = 'all'"
            "    AND country_of_birth_detail = 'all'"
            f"  GROUP BY {_GEO}, region_of_birth"
            ") WHERE total IS NOT NULL AND null_parts = 0"
            "  AND parts IS NOT NULL AND parts <> total"
        ),
        "mustBe": 0,
    },
    {
        "name": "sub_regions_equal_their_member_countries",
        "description": (
            "Each sub_region_of_birth subtotal (country_of_birth = 'all') "
            "equals the sum of its member countries (served at "
            "sub_region_of_birth = 'all', country_of_birth_detail = 'all') per "
            "year x geography, with membership per the B05006 table layout "
            "inlined as a VALUES map - this is what ties the country rows to "
            "their sub-region. NULL-guarded, no tolerance."
        ),
        "dimension": "consistency",
        "query": (
            f"WITH m(country_of_birth, sub_region) AS (VALUES {_MEMBERSHIP_VALUES}) "
            "SELECT COUNT(*) FROM ("
            "  SELECT f.year, f.county_fips, f.district_code, f.tract_geoid,"
            "    COALESCE(m.sub_region, f.sub_region_of_birth) AS bucket,"
            "    MAX(CASE WHEN f.sub_region_of_birth <> 'all'"
            "        THEN f.population_count END) AS total,"
            "    SUM(CASE WHEN f.sub_region_of_birth = 'all'"
            "        THEN f.population_count END) AS parts,"
            "    COUNT(CASE WHEN f.sub_region_of_birth = 'all'"
            "          AND f.population_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object} f"
            "  LEFT JOIN m ON f.country_of_birth = m.country_of_birth"
            "  WHERE f.country_of_birth_detail = 'all' AND ("
            "    (f.sub_region_of_birth <> 'all' AND f.country_of_birth = 'all')"
            "    OR (f.sub_region_of_birth = 'all' AND m.sub_region IS NOT NULL))"
            "  GROUP BY f.year, f.county_fips, f.district_code, f.tract_geoid, bucket"
            ") WHERE total IS NOT NULL AND null_parts = 0"
            "  AND parts IS NOT NULL AND parts <> total"
        ),
        "mustBe": 0,
    },
    {
        "name": "sub_regions_plus_direct_countries_equal_region",
        "description": (
            "Sub-regions do not cover every region: the countries published "
            "directly under a region (europe_nec, asia_nec, africa_nec; fiji, "
            "marshall_islands, micronesia, oceania_nec; canada, "
            "other_northern_america - northern_america has no sub-regions) "
            "complete it. Per year x geography x region, the sub-region "
            "subtotals plus those direct countries sum exactly to the region's "
            "'all' row. NULL-guarded, no tolerance."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, region_of_birth,"
            "    MAX(CASE WHEN sub_region_of_birth = 'all'"
            "        AND country_of_birth = 'all' THEN population_count END)"
            "      AS total,"
            "    SUM(CASE WHEN sub_region_of_birth <> 'all'"
            f"        OR country_of_birth IN ({_sql_list(DIRECT_COUNTRIES)})"
            "        THEN population_count END) AS parts,"
            "    COUNT(CASE WHEN (sub_region_of_birth <> 'all'"
            f"          OR country_of_birth IN ({_sql_list(DIRECT_COUNTRIES)}))"
            "          AND population_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            "  WHERE region_of_birth <> 'all' AND country_of_birth_detail = 'all'"
            f"  GROUP BY {_GEO}, region_of_birth"
            ") WHERE total IS NOT NULL AND null_parts = 0"
            "  AND parts IS NOT NULL AND parts <> total"
        ),
        "mustBe": 0,
    },
    {
        "name": "uk_and_china_details_partition_their_country",
        "description": (
            "country_of_birth_detail is an exact partition under united_kingdom "
            "(united_kingdom_excluding_england_and_scotland + england + "
            "scotland) and china (china_excluding_hong_kong_and_taiwan + "
            "hong_kong + taiwan): the three detail rows sum to the country's "
            "detail 'all' row per year x geography. NULL-guarded."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, country_of_birth,"
            "    MAX(CASE WHEN country_of_birth_detail = 'all'"
            "        THEN population_count END) AS total,"
            "    SUM(CASE WHEN country_of_birth_detail <> 'all'"
            "        THEN population_count END) AS parts,"
            "    COUNT(CASE WHEN country_of_birth_detail <> 'all'"
            "          AND population_count IS NULL THEN 1 END) AS null_parts,"
            "    COUNT(CASE WHEN country_of_birth_detail <> 'all' THEN 1 END)"
            "      AS n_parts"
            "  FROM {object}"
            f"  WHERE country_of_birth IN ({_sql_list(PARTITIONED_PARENTS)})"
            f"  GROUP BY {_GEO}, country_of_birth"
            ") WHERE total IS NOT NULL AND null_parts = 0 AND n_parts = 3"
            "  AND parts <> total"
        ),
        "mustBe": 0,
    },
    {
        "name": "azores_within_portugal",
        "description": (
            "The one nested, non-partition value: azores_islands (B05006 "
            "_025E) is a SUBSET of portugal (_024E) - the Census publishes no "
            "'rest of Portugal' cell - so per year x geography the Azores count "
            "is at most Portugal's (<=, never equality) and it is excluded from "
            "every partition check. NULL-guarded."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO},"
            "    MAX(CASE WHEN country_of_birth_detail = 'all'"
            "        THEN population_count END) AS portugal,"
            f"    MAX(CASE WHEN country_of_birth_detail = '{SUBSET_DETAIL[1]}'"
            "        THEN population_count END) AS azores"
            "  FROM {object}"
            f"  WHERE country_of_birth = '{SUBSET_DETAIL[0]}'"
            f"  GROUP BY {_GEO}"
            ") WHERE portugal IS NOT NULL AND azores IS NOT NULL"
            "  AND azores > portugal"
        ),
        "mustBe": 0,
    },
    {
        "name": "sparse_axes_follow_the_hierarchy_design",
        "description": (
            "Structural fact of the four-axis design: a non-'all' "
            "sub_region_of_birth appears only with a non-'all' region and "
            "country_of_birth = country_of_birth_detail = 'all'; a non-'all' "
            "country_of_birth only with a non-'all' region and "
            "sub_region_of_birth = 'all'; a non-'all' country_of_birth_detail "
            "only under its parent country (united_kingdom, china, portugal). "
            "No other cross is published - never a fabricated cell."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE"
            " (sub_region_of_birth <> 'all' AND (region_of_birth = 'all'"
            "   OR country_of_birth <> 'all' OR country_of_birth_detail <> 'all'))"
            " OR (country_of_birth <> 'all' AND (region_of_birth = 'all'"
            "   OR sub_region_of_birth <> 'all'))"
            " OR (country_of_birth_detail <> 'all' AND"
            "   country_of_birth || '/' || country_of_birth_detail"
            f"   NOT IN ({_DETAIL_PAIRS}))"
        ),
        "mustBe": 0,
    },
    {
        "name": "values_nest_in_one_parent",
        "description": (
            "Hierarchy integrity: every country_of_birth and sub_region_of_birth "
            "value belongs to exactly one region_of_birth across all rows (a "
            "cell routed to the wrong region by the per-era label join would "
            "surface here as a value under two regions)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            "  SELECT 'country' AS axis, country_of_birth AS v FROM {object}"
            "  WHERE country_of_birth <> 'all'"
            "  GROUP BY country_of_birth HAVING COUNT(DISTINCT region_of_birth) > 1"
            "  UNION ALL"
            "  SELECT 'sub_region', sub_region_of_birth FROM {object}"
            "  WHERE sub_region_of_birth <> 'all'"
            "  GROUP BY sub_region_of_birth"
            "  HAVING COUNT(DISTINCT region_of_birth) > 1"
            ")"
        ),
        "mustBe": 0,
    },
    {
        "name": "added_2022_countries_absent_before_2022",
        "description": (
            "The ten countries B05006 first tabulated in vintage "
            f"{FIRST_2022_ERA_VINTAGE} ({', '.join(ADDED_2022_COUNTRIES)}) never "
            f"appear before {FIRST_2022_ERA_VINTAGE}: before then they were "
            "counted inside residual buckets, and a pre-2022 row for one of "
            "them would mean an id-keyed (not label-keyed) era join."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            f" WHERE year < {FIRST_2022_ERA_VINTAGE}"
            f"   AND country_of_birth IN ({_sql_list(ADDED_2022_COUNTRIES)})"
        ),
        "mustBe": 0,
    },
    {
        "name": "rows_per_geography_by_era",
        "description": (
            "Shape the partition checks assume: every year x geography carries "
            f"exactly {ROWS_PER_GEOGRAPHY['era_2022']} rows from vintage "
            f"{FIRST_2022_ERA_VINTAGE} ({ROWS_PER_GEOGRAPHY['era_2020']} "
            "before) - every published B05006 cell but the Americas subtotal - "
            "and exactly one all-'all' total row with a non-NULL count, so a "
            "missing or masked cell surfaces as a failure instead of a silently "
            "skipped group."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT {_GEO}, COUNT(*) AS n,"
            "    COUNT(CASE WHEN region_of_birth = 'all'"
            "          AND sub_region_of_birth = 'all' AND country_of_birth = 'all'"
            "          AND country_of_birth_detail = 'all'"
            "          AND population_count IS NOT NULL THEN 1 END) AS n_total"
            "  FROM {object}"
            f"  GROUP BY {_GEO}"
            f") WHERE n <> CASE WHEN year >= {FIRST_2022_ERA_VINTAGE}"
            f"               THEN {ROWS_PER_GEOGRAPHY['era_2022']}"
            f"               ELSE {ROWS_PER_GEOGRAPHY['era_2020']} END"
            "  OR n_total <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "no_null_estimates_or_margins",
        "description": (
            "B05006 publishes no annotation sentinels in vintages 2020-2024, so "
            "no estimate or margin is NULL. A NULL here means a new sentinel "
            "(e.g. a controlled estimate's margin) in a future vintage and must "
            "be looked at and documented, not passed."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM {object}"
            " WHERE population_count IS NULL OR population_count_moe IS NULL"
        ),
        "mustBe": 0,
    },
    {
        "name": "county_rows_sum_to_state",
        "description": (
            "Geographic additivity: for every year x categorical cell the 159 "
            "county counts sum exactly to the state count (ACS counts at nested "
            "geographies of one vintage come from the same weighted microdata; "
            "verified on the bronze). District rows are excluded on purpose: "
            "the Census-only SDUs are dropped, so districts are not additive "
            "to the state (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT year, {_CAT},"
            "    MAX(CASE WHEN county_fips IS NULL AND district_code IS NULL"
            "          AND tract_geoid IS NULL THEN population_count END)"
            "      AS state_total,"
            "    SUM(CASE WHEN county_fips IS NOT NULL"
            "          THEN population_count END) AS county_sum,"
            "    COUNT(CASE WHEN county_fips IS NOT NULL"
            "          AND population_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            f"  GROUP BY year, {_CAT}"
            ") WHERE state_total IS NOT NULL AND null_parts = 0"
            "  AND county_sum IS NOT NULL AND county_sum <> state_total"
        ),
        "mustBe": 0,
    },
    {
        "name": "tract_rows_sum_to_state",
        "description": (
            "Geographic additivity at tract grain: for every year x categorical "
            "cell the 2,796 tract counts sum exactly to the state count (the "
            "2020-vintage tracts tile the state). A dropped or duplicated tract "
            "or a mis-assembled GEOID breaks this (NULL-guarded)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM ("
            f"  SELECT year, {_CAT},"
            "    MAX(CASE WHEN county_fips IS NULL AND district_code IS NULL"
            "          AND tract_geoid IS NULL THEN population_count END)"
            "      AS state_total,"
            "    SUM(CASE WHEN tract_geoid IS NOT NULL"
            "          THEN population_count END) AS tract_sum,"
            "    COUNT(CASE WHEN tract_geoid IS NOT NULL"
            "          AND population_count IS NULL THEN 1 END) AS null_parts"
            "  FROM {object}"
            f"  GROUP BY year, {_CAT}"
            ") WHERE state_total IS NOT NULL AND null_parts = 0"
            "  AND tract_sum IS NOT NULL AND tract_sum <> state_total"
        ),
        "mustBe": 0,
    },
    {
        "name": "at_most_one_geography_fk_per_row",
        "description": (
            "Structural fact: a row carries at most one geography FK (state "
            "rows none; county/district/tract rows exactly their own)."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE"
            " (CASE WHEN county_fips IS NOT NULL THEN 1 ELSE 0 END"
            "  + CASE WHEN district_code IS NOT NULL THEN 1 ELSE 0 END"
            "  + CASE WHEN tract_geoid IS NOT NULL THEN 1 ELSE 0 END) > 1"
        ),
        "mustBe": 0,
    },
]

# Topic-specific caveats FIRST (compose_limitations): Data Talk grounds on a
# 500-char sentence-truncated prefix, so the hierarchy and pins must lead.
LIMITATIONS = _acs.compose_limitations(
    "Place of birth is a hierarchy on four categoricals and only 'all' rows "
    "overlap, so never sum across more than one axis: region_of_birth "
    "partitions the total; country_of_birth values exist only under their "
    "own region (with sub_region_of_birth = 'all') and partition it; "
    "sub_region_of_birth subtotals exist only with country_of_birth = 'all'; "
    "country_of_birth_detail splits united_kingdom and china exactly, while "
    "portugal's only detail, azores_islands, is a subset of portugal. The "
    "sub-regions of a region do not always cover it: europe_nec, asia_nec, "
    "africa_nec, fiji, marshall_islands, micronesia, and oceania_nec are "
    "published directly under their region, and northern_america (canada, "
    "other_northern_america) has no sub-regions. Ten countries were first "
    f"tabulated in vintage {FIRST_2022_ERA_VINTAGE} "
    f"({', '.join(ADDED_2022_COUNTRIES)}); before that they were counted "
    f"inside {', '.join(NON_COMPARABLE_RESIDUALS)}, so those residual buckets "
    "are not comparable across 2021-2022 and must never be summed with a "
    "later split-out country to rebuild the old bucket. Region and sub-region "
    "subtotals are unaffected. The universe excludes people born at sea: the "
    "total equals the foreign-born count of foreign_born_population through "
    "2022 and is 32 (2023) or 29 (2024) people lower from 2023 (one Cobb "
    "County tract and its county and school-district parents), so compare "
    "the two topics with <=, not equality. B05006's Americas subtotal is not "
    "served; it equals latin_america + northern_america, which are served as "
    "regions to match foreign_born_population. Names: georgia_country is the "
    "nation of Georgia in Western Asia, not the U.S. state; korea is "
    "undivided; czechoslovakia includes the Czech Republic and Slovakia; "
    "united_kingdom includes the Crown Dependencies; china includes Hong Kong "
    "and Taiwan; west_indies and the other_* and *_nec values are residual "
    "buckets, not countries. Most country cells are 0 at tract and small-"
    "county grain, with margins far larger than the estimate."
)


# --- Bronze reading -------------------------------------------------------------


def _detect_era(df: pl.DataFrame, vintage: int, file_name: str) -> str:
    """Era by column signature, cross-checked against the download's pin.

    The column signature decides; the downloader's vintage -> era map is the
    independent witness. Disagreement means the bronze and the pinned label
    maps diverged - hard-fail rather than map countries by the wrong era.
    """
    era = detect_era_by_columns(df, ERA_SIGNATURES)
    if era is None:
        raise ValueError(f"{file_name}: no B05006 era signature matches")
    if ERA_BY_VINTAGE[vintage] is not ERA_LABELS[era]:
        raise ValueError(
            f"{file_name}: column signature says {era} but download.py pins "
            f"vintage {vintage} to the other era"
        )
    return era


def _verify_columns(df: pl.DataFrame, era: str, file_name: str) -> None:
    """Rename coverage in both directions: every pinned column present, none extra.

    A missing pinned column would silently NULL in gold; an unexpected
    B05006 column would be a cell the era's label map cannot route.
    """
    expected = ERA_VARIABLES[era]
    _acs.require_columns(df, list(expected), file_name)
    expected_set = set(expected)
    unmatched = sorted(
        c for c in df.columns if c.startswith("B05006_") and c not in expected_set
    )
    if unmatched:
        logger.error(f"{file_name}: unmatched B05006 columns for {era}: {unmatched}")
        raise ValueError(f"{file_name}: unexpected B05006 columns {unmatched}")


def _cross_check_foreign_born_total(
    df: pl.DataFrame, vintage: int, level: str, manifest
) -> None:  # noqa: ANN001
    """Compare the B05006 total with B05002's foreign-born count (sibling bronze).

    B05006's universe excludes people born at sea, so its total is at most
    B05002_013E everywhere (equal through 2022; the Cobb born-at-sea chain
    from 2023). A B05006 total ABOVE the B05002 count contradicts both tables'
    universes and hard-fails; the gap summary is recorded for the review. The
    sibling bronze is a cross-check only - skipped with a warning if absent.
    """
    path = SIBLING_BRONZE_DIR / _acs.bronze_file_name(vintage, level, batch=1)
    if not path.exists():
        logger.warning(f"born-at-sea cross-check skipped: {path} not found")
        manifest.add_note(f"born_at_sea_gap_{vintage}_{level}", "skipped")
        return
    sibling, _ = _acs.read_acs_bronze(path)
    if SIBLING_FOREIGN_BORN not in sibling.columns:
        logger.warning(f"born-at-sea cross-check skipped: no {SIBLING_FOREIGN_BORN}")
        manifest.add_note(f"born_at_sea_gap_{vintage}_{level}", "skipped")
        return
    keys = _acs.BATCH_JOIN_KEYS[level]
    joined = df.select(*keys, "B05006_001E").join(
        sibling.select(
            *keys, pl.col(SIBLING_FOREIGN_BORN).cast(pl.Int64).alias("_b05002")
        ),
        on=keys,
        how="inner",
        validate="1:1",
    )
    gap = joined.with_columns(
        (pl.col("_b05002") - pl.col("B05006_001E")).alias("_gap")
    ).filter(pl.col("_gap") != 0)
    if gap.filter(pl.col("_gap") < 0).height:
        raise ValueError(
            f"{level} {vintage}: B05006 total exceeds B05002 foreign-born "
            f"count: {gap.filter(pl.col('_gap') < 0).head(5).to_dicts()}"
        )
    summary = {
        "geographies_compared": joined.height,
        "geographies_with_gap": gap.height,
        "gaps": [
            {"geo": "/".join(r[k] for k in keys), "gap": r["_gap"]}
            for r in gap.head(10).iter_rows(named=True)
        ],
    }
    manifest.add_note(f"born_at_sea_gap_{vintage}_{level}", summary)


# --- Reshaping -------------------------------------------------------------------


def _long_frame(df: pl.DataFrame, vintage: int, era: str, manifest) -> pl.DataFrame:  # noqa: ANN001
    """Wide geography rows -> one row per (geography, served cell).

    The Americas subtotal has no clean place on the six-region axis (it is
    exactly latin_america + northern_america), so its E/M columns are left
    out of the unpivot - one row per geography dropped, logged + recorded.
    Estimates and margins are unpivoted with parallel column lists (cell k's
    E and M land on the same row index; asserted). Each cell is then keyed by
    id + label and mapped onto the four categoricals by LABEL, era-aware.
    """
    served = {
        cell: label
        for cell, label in ERA_LABELS[era].items()
        if label != AMERICAS_LABEL
    }
    logger.info(
        f"Vintage {vintage}: dropping {df.height} Americas-subtotal row(s) "
        f"({ERA_AMERICAS_KEY[era]})"
    )
    manifest.record_filtered(
        vintage,
        df.height,
        "B05006 Americas subtotal not served (= latin_america + northern_america)",
    )

    e_cols = [f"{cell}E" for cell in served]
    m_cols = [f"{cell}M" for cell in served]
    geo = ["county_fips", "district_code", "tract_geoid", "detail_level"]
    est = df.select(*geo, *e_cols).unpivot(
        index=geo, on=e_cols, variable_name="_cell", value_name="population_count"
    )
    moe = df.select(m_cols).unpivot(
        on=m_cols, variable_name="_cell_m", value_name="population_count_moe"
    )
    long = pl.concat([est, moe], how="horizontal")
    misaligned = long.filter(
        pl.col("_cell").str.slice(0, 10) != pl.col("_cell_m").str.slice(0, 10)
    ).height
    if misaligned:
        raise ValueError(f"{era} {vintage}: E/M unpivot misaligned ({misaligned})")

    source_by_column = {
        f"{cell}E": _source_key(cell, label) for cell, label in served.items()
    }
    maps = ERA_AXIS_MAPS[era]
    long = long.with_columns(
        pl.col("_cell").replace_strict(source_by_column).alias("_source")
    ).with_columns(
        pl.col("_source").replace_strict(maps[col]).alias(col)
        for col in CATEGORICAL_COLUMNS
    )
    for col in CATEGORICAL_COLUMNS:
        manifest.record_categorical(
            column=col,
            map_dict=maps[col],
            bronze_series=long["_source"],
            gold_series=long[col],
        )
    return long.drop("_cell", "_cell_m", "_source").with_columns(
        pl.lit(vintage, dtype=pl.Int32).alias("year")
    )


def transform_group(
    paths: list[Path], vintage: int, level: str, manifest
) -> pl.DataFrame:  # noqa: ANN001
    """One (vintage, level) batch group -> one row per geography x served cell."""
    # The era comes from the MERGED column signature, so the files are
    # recorded under it once detected (a mismatch raises before any is).
    df = _acs.merge_batches(
        paths,
        vintage,
        level,
        manifest,
        era=lambda merged: _detect_era(merged, vintage, paths[0].name),
    )
    era = _detect_era(df, vintage, paths[0].name)
    manifest.record_bronze(vintage, df.height)
    _verify_columns(df, era, paths[0].name)

    # Sentinels are NULLed on the raw cells (none exist in 2020-2024; the
    # guard is for future vintages). strict=True on purpose - see docstring.
    # Masks are recorded before the SDU drop so counts match the bronze scan.
    variables = list(ERA_VARIABLES[era])
    df = df.with_columns(pl.col(c).cast(pl.Int64, strict=True) for c in variables)
    df = _acs.null_sentinels(df, variables, manifest, vintage)
    _cross_check_foreign_born_total(df, vintage, level, manifest)

    df = _acs.assemble_geography(df, level)
    if level == "districts":
        df = _acs.sdu_to_district_code(df, manifest, vintage)
    return _long_frame(df, vintage, era, manifest)


# --- Contract ---------------------------------------------------------------------


def _categorical_column(
    name: str, values: tuple[str, ...], description: str, example: str, short: str
) -> dict:
    """Contract dict for one served categorical (enum in Census table order)."""
    return {
        "name": name,
        "type": "string",
        "nullable": False,
        "validValues": list(values),
        "example": example,
        "short_description": short,
        "description": description,
    }


def _contract_columns() -> list[dict]:
    """The in-code schema declaration, in STANDARD_COLUMNS order (no detail_level)."""
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2024,
            "description": (
                "ACS 5-year vintage END year: 2024 covers the pooled "
                "2020-2024 survey period. Consecutive vintages overlap."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13135",
            "description": (
                "5-digit county FIPS code (state 13 + county). Populated "
                "only on county-level rows."
            ),
        },
        {
            "name": "district_code",
            "type": "string",
            "example": "667",
            "description": (
                "GCD school district code (FK to the education districts "
                "dimension). Populated only on district-level rows - "
                "Census unified-school-district estimates mapped onto the "
                "~180 standard districts via the dimension's "
                "district_census_id."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "example": "13067030245",
            "description": (
                "11-digit census tract GEOID (2020 boundaries). Populated "
                "only on tract-level rows."
            ),
        },
        _categorical_column(
            "region_of_birth",
            REGION_OF_BIRTH_VALUES,
            "World region of birth, with the same six values as "
            "foreign_born_population's region_of_birth: europe, asia, africa, "
            "oceania, latin_america (the Caribbean, Central America including "
            "Mexico, and South America), northern_america (Canada and other "
            "Northern America). 'all' is the whole foreign-born population "
            "(excluding people born at sea). With the other three columns at "
            "'all' the six regions partition the total exactly. B05006 groups "
            "latin_america and northern_america under an Americas subtotal, "
            "which is not served (it is exactly their sum). Every sub-region "
            "and country row carries its region here, so pin region_of_birth "
            "before breaking down by sub_region_of_birth or country_of_birth.",
            "latin_america",
            "World region the foreign born were born in; pin it to reach its "
            "sub-regions and countries.",
        ),
        _categorical_column(
            "sub_region_of_birth",
            SUB_REGION_OF_BIRTH_VALUES,
            "Census sub-region subtotal within region_of_birth (e.g. "
            "northern_europe, eastern_asia, western_africa, caribbean, "
            "central_america - which includes Mexico - and south_america). "
            "Served only with country_of_birth = 'all': the countries of a "
            "sub-region are served at sub_region_of_birth = 'all' under their "
            "region, so a country row does not name its sub-region. The "
            "sub-regions do not always cover their region: europe_nec, "
            "asia_nec, africa_nec, fiji, marshall_islands, micronesia, and "
            "oceania_nec sit directly under their region, and "
            "northern_america has no sub-regions, so the sub-regions of a "
            "region sum to at most the region (exactly, for latin_america).",
            "central_america",
            "Census sub-region subtotal; served only with country_of_birth = 'all'.",
        ),
        _categorical_column(
            "country_of_birth",
            COUNTRY_OF_BIRTH_VALUES,
            "Country of birth, or a Census residual bucket, exactly as "
            "B05006 lists them (146 values from vintage 2022, 136 before). "
            "Each value appears only under its own region_of_birth with "
            "sub_region_of_birth = 'all'; with country_of_birth_detail = "
            "'all' the values of one region partition it exactly. Residual "
            "buckets are not countries: other_<sub-region> (the rest of a "
            "sub-region), <region>_nec (not elsewhere classified), and "
            "west_indies (West Indies, country not specified). Naming: "
            "georgia_country is the nation of Georgia (Western Asia), never "
            "the U.S. state; micronesia is the Federated States of "
            "Micronesia, a country; burma_myanmar is labeled "
            "Burma before 2022; korea is undivided (North and South); "
            "czechoslovakia includes the Czech Republic and Slovakia; congo "
            "is the Republic of the Congo, distinct from "
            "democratic_republic_of_congo (formerly Zaire); united_kingdom "
            "includes the Crown Dependencies and china includes Hong Kong and "
            "Taiwan (their parts are on country_of_birth_detail). First "
            f"tabulated in vintage {FIRST_2022_ERA_VINTAGE}, absent before: "
            f"{', '.join(ADDED_2022_COUNTRIES)}. Not comparable across "
            f"2021-2022 (they held those countries before): "
            f"{', '.join(NON_COMPARABLE_RESIDUALS)}.",
            "mexico",
            "Country of birth (or residual bucket); pin region_of_birth to "
            "the country's region first.",
        ),
        _categorical_column(
            "country_of_birth_detail",
            COUNTRY_OF_BIRTH_DETAIL_VALUES,
            "Finer place of birth the Census publishes inside three "
            "country_of_birth entries, served only under that country ('all' "
            "everywhere else): united_kingdom = "
            "united_kingdom_excluding_england_and_scotland + england + "
            "scotland, and china = china_excluding_hong_kong_and_taiwan + "
            "hong_kong + taiwan (exact partitions); portugal's only detail is "
            "azores_islands, a SUBSET of portugal (the Census publishes no "
            "'rest of Portugal' cell), so the portugal details never sum to "
            "portugal.",
            "hong_kong",
            "Parts of united_kingdom and china, and portugal's Azores.",
        ),
        {
            "name": "population_count",
            "type": "int64",
            "unit": "count",
            "key_metric": True,
            "example": 233808,
            "null_meaning": (
                "Never NULL in vintages 2020-2024: B05006 publishes no "
                "annotation codes. A NULL in a future vintage would mean the "
                "Census published an annotation code (suppressed or "
                "inapplicable) instead of an estimate."
            ),
            "short_description": (
                "Estimated foreign-born residents born in the region, "
                "sub-region, or country."
            ),
            "description": (
                "ACS 5-year estimate of the number of foreign-born residents "
                "(excluding people born at sea) in the (region_of_birth, "
                "sub_region_of_birth, country_of_birth, "
                "country_of_birth_detail) cell - always one published B05006 "
                "cell, never derived. A survey estimate, not a full count: "
                "most country cells are 0 at tract and small-county grain - "
                "see population_count_moe."
            ),
        },
        {
            "name": "population_count_moe",
            "type": "int64",
            "unit": "count",
            "null_meaning": (
                "Never NULL in vintages 2020-2024. A NULL margin next to a "
                "present estimate would be a controlled estimate (fixed to "
                "official totals, so no sampling error is published) - never "
                "suppression."
            ),
            "description": (
                "90 percent margin of error for population_count, as "
                "published by the Census for the same cell (never recomputed). "
                "Zero-estimate cells carry the standard small-cell margin, "
                "often larger than nearby non-zero estimates. Never the "
                "headline metric."
            ),
        },
    ]


def _write_contract() -> None:
    """Emit the ODCS contract from the in-code declaration (after export)."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "The foreign-born population by place of birth from the American "
            "Community Survey 5-year estimates (detailed table B05006, Place "
            "of Birth for the Foreign-Born Population in the United States), "
            "for Georgia at state, county, school district, and census tract "
            "geography, vintages 2020-2024: the total, six world regions, 17 "
            "sub-regions, and every country or residual area of birth the "
            "Census tabulates (146 from 2022, 136 before), with the United "
            "Kingdom, China, and Portugal detail, each with its 90 percent "
            "margin of error."
        ),
        title="Foreign-Born Population by Country of Birth (ACS)",
        summary=(
            "Where Georgia's foreign-born residents were born - world region, "
            "sub-region, and about 150 countries - ACS 5-year estimates down "
            "to the census tract."
        ),
        columns=_contract_columns(),
        source="U.S. Census Bureau, American Community Survey 5-Year Estimates",
        source_url="https://data.census.gov/table/ACSDT5Y2024.B05006?g=040XX00US13",
        update_frequency="annual",
        year_range=(int(min(_acs.VINTAGES)), int(max(_acs.VINTAGES))),
        limitations=LIMITATIONS,
        quality_checks=QUALITY_CHECKS,
        dependent_filters=[
            {
                "primary": "region_of_birth",
                "dependent": "country_of_birth",
                "note": (
                    "country_of_birth values other than 'all' exist only under "
                    "their own region_of_birth (with sub_region_of_birth = "
                    "'all'): pin region_of_birth to the country's region "
                    "first - e.g. mexico is under latin_america (Central "
                    "America), not northern_america (Canada and other "
                    "Northern America only). Under the default 'all' region "
                    "pin the only country row is 'all'."
                ),
            },
            {
                "primary": "region_of_birth",
                "dependent": "sub_region_of_birth",
                "note": (
                    "sub_region_of_birth values other than 'all' exist only "
                    "under their own region_of_birth and with "
                    "country_of_birth = 'all'."
                ),
            },
            {
                "primary": "country_of_birth",
                "dependent": "country_of_birth_detail",
                "note": (
                    "country_of_birth_detail values other than 'all' exist "
                    "only under country_of_birth united_kingdom or china "
                    "(region europe / asia) or portugal (azores_islands, a "
                    "subset of portugal)."
                ),
            },
        ],
        default_detail="counties",
        # B05006 publishes no suppression markers or annotation sentinels.
        suppressed_to_null=False,
        zero_is_real=True,
        search_aliases={
            "en": [
                "country of origin",
                "origin country",
                "birthplace",
                "immigrants by country",
                "where immigrants come from",
                "immigrant origins",
                "world region",
                "immigrants",
                "immigration",
            ],
            "es": [
                "país de origen",
                "país de nacimiento",
                "lugar de nacimiento",
                "inmigrantes por país",
                "de dónde vienen",
                "origen de inmigrantes",
                "región de origen",
                "inmigrantes",
                "inmigrante",
            ],
        },
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    groups: dict[tuple[int, str], list[Path]] = {}
    for path in sorted(BRONZE_DIR.glob("*.json")):
        match = FILE_RE.match(path.name)
        if not match:
            raise ValueError(f"unexpected bronze file name: {path.name}")
        vintage, level = int(match["vintage"]), match["level"]
        if level not in _acs.LEVEL_TO_DETAIL:
            raise ValueError(f"{path.name}: unknown level {level!r}")
        groups.setdefault((vintage, level), []).append(path)
    if not groups:
        raise RuntimeError(f"no bronze files found in {BRONZE_DIR}")

    # One (vintage, level) batch set at a time keeps peak memory to one
    # group's wide frame plus the accumulated long frames.
    frames: list[pl.DataFrame] = []
    for (vintage, level), paths in sorted(groups.items()):
        logger.info(f"Processing {level} {vintage}: {len(paths)} batch file(s)")
        frames.append(transform_group(paths, vintage, level, manifest))

    combined = pl.concat(harmonize_columns(frames, STANDARD_COLUMNS, TARGET_TYPES))
    del frames

    assert_no_natural_key_collisions(
        combined, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break is moot (a pinned pull yields exactly one row per key and the
    # guard above proves it); the explicit sort_col keeps the decision documented.
    combined = deduplicate_by_levels(combined, DEDUP_KEYS, sort_col="population_count")
    combined = null_aggregate_geography(
        combined,
        detail_level_col="detail_level",
        geography_rules=CENSUS_DOMAIN_CONFIG["detail_level_geography_rules"],
    )

    spike_result = check_null_rate_spikes(combined, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")

    validate_output(combined, required_non_null=["year"])
    manifest.record_gold_from_dataframe(combined)
    manifest.compute_metric_stats(combined, METRIC_COLUMNS)
    export_to_parquet(
        combined,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=CENSUS_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)
    del combined

    _write_contract()

    run_topic_validation(GOLD_DIR)
    logger.info("foreign_born_by_country_of_birth transform complete")


if __name__ == "__main__":
    main()

"""Emit ODCS v3.2.0 data contracts directly from a transform's schema declaration.

This module is the single source of truth for projecting a topic's in-code
schema declaration (the ``columns=[...]`` list each ``transform.py`` already
authors, plus topic-level metadata) into a git-tracked ODCS contract under
``contracts/{main_topic}/{topic}.odcs.yaml``.

It folds in the projection logic that previously lived in
``scripts/generate_contracts.py`` — column properties, ``column_role``,
``detail_levels`` / ``default_detail``, quality SQL, descriptions, ``sub_topic``,
``year_range`` — so the contract is emitted at transform time with NO separate
generate step and NO ``_metadata.json`` intermediary.

Metric units (``unit``)
-----------------------
The metric semantics are authored in the transform's column declaration via an
optional per-column ``"unit"`` key (omit it for unitless/exempt columns). The
emitter projects that marker to a first-class per-property custom property
``unit`` (mirroring the established ``column_role`` pattern) AND derives the
range-check quality SQL from it:

- ``proportion`` -> bounded on [0, 1] (``{n}_within_unit_interval``);
- ``ratio`` -> non-negative, may exceed 1 (``{n}_non_negative``);
- ``count`` -> non-negative (``{n}_non_negative``);
- ``rate_per_population`` -> non-negative (``{n}_non_negative``);
- ``rate_per_area`` -> non-negative (``{n}_non_negative``): a quantity per
  unit of land area (people per square mile); the per-area factor lives in
  the column name, as ``rate_per_population`` keeps its per-N factor there;
- ``area`` -> non-negative (``{n}_non_negative``): a land area (square miles);
- ``signed_count`` / ``signed_rate_per_population`` -> NO derived range check:
  a net flow (net migration, a net change in a stock) is legitimately negative,
  so there is no lower bound to assert. The signed twins are otherwise the same
  classes as ``count`` / ``rate_per_population`` (a signed count may carry
  ``metric_component``; the signed rate is not a percentage unit);
- ``score`` / ``rating`` / ``percentile`` -> within ``[value_min, value_max]``
  when bounds are resolvable (``percentile`` defaults to 0-100) (``{n}_within_range``);
- ``currency`` -> no derived range check.

Neither per-area unit is a percentage unit (a density is routinely in the
hundreds or thousands) and neither is a count, so neither may carry
``metric_component``: a topic publishing population and land area gives its
pooled-density formula in ``usage``.

``validate.py`` reads the marker back from the contract (``proportion`` ->
bounded bucket, ``ratio`` -> ratio bucket), so the contract — not ``validate.py``
— is the source of the percentage classification.

``rate_per_population`` vs ``ratio``: both are non-negative and unbounded above,
but ``ratio`` means a decimal fraction rescaled from a 0-100 source that SHOULD
sit near 1 (the percentage-scale check fails a ``ratio`` column whose median
exceeds 1.5, reading it as un-divided 0-100 values). A population-scaled rate —
deaths per 100,000 residents, cases per 1,000 juveniles — is a different
quantity: its natural magnitude is tens or hundreds, so it is deliberately NOT a
percentage unit and is exempt from the scale check. The per-N scale factor lives
in the column name (``death_rate_per_100k``, ``birth_rate_per_1k``,
``er_visits_per_1000_beneficiaries``), not in the unit. The range check and the
dashboard's ``[0, auto]`` axis are scale-independent, but a pooled figure
(MCP ``aggregate(agg='weighted_rate')``, Data Talk's pooled rate) and the Poisson
analysis are not: they read the factor from the name through
:mod:`src.utils.rate_scale` (``value = scale * numerator / denominator``), so
:func:`_validate_unit` refuses a per-population rate whose name does not spell
it. Marking such a column ``ratio`` instead would fail validation outright.

Key-metric semantics
--------------------
Three properties (``key_metric`` / ``key_metric_grain_contributor`` /
``metric_component``) make a fact table's headline metric machine-readable. They
are parsed by the registry (``src/api/registry.py``) and surfaced on the serving
layer -- the REST schema endpoint, MCP ``describe_dataset``, and (as
``is_key_metric``) the ``query_dataset``/``aggregate`` result columns -- not just
in the contract file:

- ``key_metric`` -- authored ``"key_metric": true`` on EXACTLY ONE column: the
  single metric a consumer is most likely to want given the topic description
  (prefer a score/proportion over a count, the most granular over a category
  derived from it). Emitted both as a per-property marker AND as a schema-object
  pointer ``{property: key_metric, value: <colname>}`` so a consumer resolves the
  headline metric in one lookup (mirrors the native ``primaryKey`` <-> object
  ``grain`` duality). ``build_contract`` RAISES when a table with metric columns
  declares no key metric; ``build_properties`` RAISES when more than one is
  declared. A categorical key metric (rare: a category with no underlying
  numeric) requires an explicit ``"key_metric_categorical": true`` opt-in.
- ``key_metric_grain_contributor`` -- AUTO-DERIVED (no authoring): the grain
  columns that disaggregate the key metric, i.e. ``grain`` minus ``year`` minus
  the geography columns (:data:`GEOGRAPHY_GRAIN_COLUMNS`). Keeps ``demographic``
  (a non-geography FK) and every categorical axis (``test_component``,
  ``grade_level``, ...). Take the distinct values of these columns and no key
  metric value is collapsed.
- ``metric_component`` -- authored ``"numerator"`` / ``"denominator"`` on the
  count column(s) that compose the key metric (only when it is a rate / average /
  proportion). The column must carry ``unit: count``.

NOTE: ``"pct_scale"`` was renamed to ``"unit"``. A leftover ``pct_scale`` key on
a column dict now RAISES so an incomplete migration fails loudly.

Additivity and value implications
----------------------------------
Two author-declared schema-object custom properties, both outside
``schema_hash`` (declaring or editing them never bumps ``version``):

- ``non_additive`` -- where adding figures together double-counts. Each entry
  ``{column, reason, metrics?, values?}`` names a grain column (a geography FK,
  the demographic FK, or a categorical) whose rows can share members, so a
  count summed across two or more of its values is NOT a total (county rows of
  an LCA listing worksites in several counties; overlapping offense groups; a
  race-alone iteration that includes Hispanic members; a hierarchy such as
  all/native/foreign_born/naturalized/noncitizen). ``metrics`` narrows it to the
  listed count columns (only ``num_tested`` double-counts across
  ``test_component``); ``values`` narrows it to the listed overlapping values
  (``active_duty`` inside ``military_connected``). A metric-column entry
  ``{column, reason, with}`` instead declares that the column overlaps the
  ``with`` metric columns in the same row (private and public coverage), so
  they must never be added to each other. A row entry's ``conditional: true``
  says only some combinations of rows overlap and the rows do not show which
  (split-grade schools' zones), so the overlap is stated as a possibility,
  never as a fact about the rows; ``overlap_share: <proportion metric>``
  names the column that shows it (a school zone's district-level share of
  summed people counted more than once, 0 where none), so the overlap is
  stated, and a sum or pooled figure refused, exactly where it is above 0.
  See :func:`_build_non_additive`.
- ``value_implications`` -- one value implies another column's value. Each
  entry ``{when: {col: [values]}, implies: {col: value}, excludes?: {col:
  [values]}, reason}`` says every row with a ``when`` value belongs to the
  ``implies`` value (born in Puerto Rico implies native-born) and can never
  belong to an ``excludes`` value (noncitizen). Data Talk's pin resolution
  (``src/mcp/hierarchy.py``) uses it. See :func:`_build_value_implications`.

A third, ``year_meaning``, is a plain sentence for a topic whose ``year`` labels
something other than when its figures were measured (a school zone's ACS
figures keyed to the school year the zones are in effect for). Data Talk tells
its narrator never to present the year as the figures' date; REST and MCP
serve it beside the schema. Also outside ``schema_hash``.

A fourth, ``pooled_rates``, lists rate metrics that pool across rows as a ratio
of sums: each ``{column, numerator, denominator}`` says ``column`` is
``numerator / denominator`` on every row (a zone's people per square mile), so
several rows together are ``SUM(numerator) / SUM(denominator)``, never an
average of the rows' rates (times the rate's per-N factor, read from its name:
deaths per 100,000 pool as ``100000 * SUM(deaths) / SUM(population)``). It is
the twin of the key metric's ``metric_component`` pair for a rate whose
denominator is not a count (land area) or that is not the key metric. MCP
``aggregate(agg='weighted_rate', metric=column)`` computes it; Data Talk gives
the pooled figure for a density asked across several zones. See
:func:`_build_pooled_rates`. Also outside ``schema_hash``.

A fifth, ``series_breaks``, lists years from which figures are not comparable
with earlier years: each ``{year, reason, metrics?}`` says a trend must not run
across the step into ``year`` (a revised rating method, a changed count basis),
optionally only for the listed metrics. See :func:`_build_series_breaks`. Also
outside ``schema_hash``.

A sixth, ``partitions``, lists no-total grain categoricals whose values
partition the whole: each ``{column, share, reason}`` says the values never
overlap and together are every member, so within a group of the other grain
columns the ``share`` (a proportion) adds up to 1 across them (OASIS's payers
of a place's births: the payer topics have no ``all`` row). Consumers show
every value side by side by default instead of forcing a single-value pin
(the Data Explorer charts each as a series, MCP ``recommended_query`` pins
none, Data Talk gives the full mix), and never sum or average the share
across them. The emitter derives a ``<column>_shares_add_up_to_one`` check
unless the topic authors one by that name. Not the storage
``partition_columns``. See :func:`_build_partitions`. Also outside
``schema_hash``.

A seventh, ``year_window``, says every figure pools several calendar years and
``year`` names the window's last year: ``{years: N, overlapping}`` (a 3-year
death rate, 2024 = 2022-2024). ``overlapping`` is read from the gold years
(two end years less than N apart share years), so consumers never trend
overlapping windows as an annual series; non-overlapping windows step by N,
and their ``year_gaps`` name missing windows, not the years inside one. See
:func:`_build_year_window`. Also outside ``schema_hash``.

An eighth, ``pooled_min_count``, is the publisher's small-count rule for pooled
figures: ``{count, reason}`` says a rate resting on fewer than ``count`` events
is withheld (OASIS: 1-4), so MCP ``weighted_rate`` and Data Talk give no
pooled figure whose summed numerator is above 0 and below ``count``. It
covers the key metric's ``metric_component`` pair and every ``pooled_rates``
entry. See :func:`_build_pooled_min_count`. Also outside ``schema_hash``.

A ninth, ``search_aliases``, is the words people search by: ``{en: [...], es:
[...]}``, short English and Spanish phrases that name the dataset in everyday
terms ("jobless" for unemployment, "faltar a la escuela" for absenteeism).
Dataset search (MCP ``search_datasets``, Data Talk, the Data Explorer) reads
them; nothing else does. See :func:`_build_search_aliases`. Also outside
``schema_hash``.

Detail levels are read from the gold the transform just wrote (the
``year=*/*.parquet`` basenames under ``output_dir``); no separate filesystem
discovery pass is needed because the transform produced exactly those files.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from itertools import pairwise
from pathlib import Path
from typing import Any

import yaml

from src.utils.rate_scale import rate_scale
from src.utils.sentinels import enum_values, find_sentinel


class _QuotedStr(str):
    """A string the YAML dumper always renders single-quoted.

    Used to force string-typed ``enum`` values and ``examples`` to emit quoted
    even when they look numeric (e.g. zero-padded codes like ``08`` / ``0189``).
    Without this, PyYAML emits ``08``/``09`` bare (not valid YAML ints) while
    quoting ``'01'``/``'10'``, producing a type-inconsistent enum that a
    YAML-1.2 / JSON-Schema / type-aware consumer can mis-coerce to an integer.
    """


def _represent_quoted_str(dumper: yaml.Dumper, data: _QuotedStr):
    return dumper.represent_scalar("tag:yaml.org,2002:str", str(data), style="'")


# Register on the SafeDumper used by write_contract so _QuotedStr scalars always
# round-trip single-quoted (plain ``str`` is unaffected — only enum/example
# values are wrapped). Module-load side effect, idempotent.
yaml.SafeDumper.add_representer(_QuotedStr, _represent_quoted_str)


def _quote_if_str(value: Any) -> Any:
    """Wrap a plain string in :class:`_QuotedStr`; other values pass through."""
    return _QuotedStr(value) if isinstance(value, str) else value


REPO = Path(__file__).resolve().parents[2]
CONTRACTS_DIR = REPO / "contracts"
STATUS_FILE = REPO / "topic-status.yaml"
ETL_ROOT = REPO / "src" / "etl"

# polars/arrow logical type -> (ODCS logicalType, physicalType hint).
TYPE_MAP: dict[str, tuple[str, str]] = {
    "int32": ("integer", "int"),
    "int64": ("integer", "bigint"),
    "float64": ("number", "double"),
    "float32": ("number", "float"),
    "string": ("string", "string"),
    "bool": ("boolean", "boolean"),
    "boolean": ("boolean", "boolean"),
    "date": ("date", "date"),
}

# Fact-table FK columns -> dimension object they reference (by exact column name).
KNOWN_FK: dict[str, str] = {
    "district_code": "districts",
    "school_code": "schools",
    "demographic": "demographics",
    "county_fips": "counties",
    "tract_geoid": "tracts",
    "block_group_geoid": "block_groups",
    "place_fips": "places",
}

# Column-name -> explicit role. Mirrors the role taxonomy the API registry uses
# to drive routing (dimension joins, the `category` filter, the metric output
# set). Baking it into the contract removes the boot-time heuristic.
FK_ROLE: dict[str, str] = {
    "district_code": "fk_district",
    "school_code": "fk_school",
    "demographic": "fk_demographic",
    "county_fips": "fk_county",
    "tract_geoid": "fk_tract",
    "block_group_geoid": "fk_block_group",
    "place_fips": "fk_place",
}

# Detail-level parquet basenames a topic may publish, in default-pick priority
# (schools > districts > counties > places > tracts > block_groups > states). Census
# topics override the element-0 default via
# ``write_data_dictionary(default_detail=...)`` — a tract default would make
# every unpinned query return ~2,800 rows/year.
DETAIL_PRIORITY: tuple[str, ...] = (
    "schools",
    "districts",
    "counties",
    "places",
    "tracts",
    "block_groups",
    "states",
)

# Allowed values of the per-column ``unit`` authoring key / contract marker.
UNIT_VALUES: frozenset[str] = frozenset(
    {
        "count",
        "proportion",
        "ratio",
        "score",
        "rating",
        "currency",
        "percentile",
        "rate_per_population",
        "signed_count",
        "signed_rate_per_population",
        "rate_per_area",
        "area",
    }
)

# Units whose values may legitimately be negative (net flows: net international
# migration, a net change in a stock). They derive NO range check, because the
# ``>= 0`` bound their unsigned twins carry would reject real values.
SIGNED_UNITS: frozenset[str] = frozenset({"signed_count", "signed_rate_per_population"})

# Units that qualify a column as a count for ``metric_component`` purposes: the
# numerator of a signed rate (net migration per 1,000) is a signed count.
COUNT_UNITS: frozenset[str] = frozenset({"count", "signed_count"})

# Geography identifier columns excluded from ``key_metric_grain_contributor``.
# These (with ``year``) are always part of the grain but are NOT the metric's
# disaggregation axes — only demographic/categorical breakdown columns are.
GEOGRAPHY_GRAIN_COLUMNS: frozenset[str] = frozenset(
    {
        "district_code",
        "school_code",
        "county_fips",
        "tract_geoid",
        "block_group_geoid",
        "place_fips",
        "state_fips",
    }
)

# Allowed values of the per-column ``metric_component`` authoring key.
METRIC_COMPONENT_VALUES: frozenset[str] = frozenset({"numerator", "denominator"})

# --- Human-readable label derivation -----------------------------------------
# A column/topic ``label`` is the Title Case display name a human sees (chart
# axis, table header, picker option) vs. the snake_case machine ``name``. It is
# auto-derived from the name by ``derive_label`` and overridable per column via
# a ``label`` key in the transform's column declaration. Tokens matching an
# acronym are upper-cased wholesale; a few unambiguous abbreviations expand;
# minor words stay lower-case unless first.
LABEL_ACRONYMS: frozenset[str] = frozenset(
    {
        # Immigration sources (ice_program, eoir_* topics, 287g labels).
        "ice",
        "eoir",
        "cbp",
        "act",
        "sat",
        "ap",
        "ib",
        "el",
        "ell",
        "esol",
        "esl",
        "sped",
        "ccrpi",
        "gaa",
        "eoc",
        "eog",
        "fte",
        "frl",
        "hope",
        "resa",
        "gnets",
        "fesr",
        "gosa",
        "gadoe",
        "sb",
        "id",
        "fips",
        "geoid",
        "wida",
        "access",
        "usda",
        "iep",
        "sgp",
        "sgm",
        "us",
        "ga",
        "nces",
        "lea",
        "rtc",
        "tfs",
        "cte",
        "ctae",
        "eip",
        "ada",
        "fy",
        "c11",
        "c12",
    }
)
# Minor words kept lower-case in Title Case (unless they are the first token).
LABEL_MINOR_WORDS: frozenset[str] = frozenset(
    {
        "of",
        "and",
        "the",
        "to",
        "per",
        "or",
        "for",
        "in",
        "by",
        "a",
        "an",
        "vs",
        "at",
        "on",
        "with",
    }
)
# Safe, unambiguous abbreviation expansions applied before Title-casing.
LABEL_EXPANSIONS: dict[str, str] = {
    "pct": "Percent",
    "num": "Number",
    "avg": "Average",
}

# FK column -> the join descriptor emitted in the schema-object ``foreign_keys``
# custom property, so non-API consumers (MCP, ad-hoc tooling) can resolve a join
# without reading the dimension contract. The ``school_code`` entry uses a
# COMPOSITE target key (district_code + school_code) because school codes are not
# globally unique — this is the accuracy fix over the old single-column join.
FK_DESCRIPTORS: dict[str, dict[str, Any]] = {
    "district_code": {
        "column": "district_code",
        "target_object": "districts",
        "target_columns": ["district_code"],
        # Must match the districts dimension contract's **join-projected**
        # attribute columns (in declared order) — incl. the cross-dataset link
        # key district_census_id — so the redundant fact-side block stays in
        # sync with what the join actually adds (asserted by
        # tests/api/test_contracts_consistency.py against
        # DimensionSpec.join_columns). Directory attributes with
        # `join_projected: false` on the dim contract (county_fips, addresses,
        # coordinates, active, …) are deliberately NOT listed here.
        "attribute_columns": ["district_name", "district_census_id", "district_type"],
        "scope": "domain",
    },
    "school_code": {
        "column": "school_code",
        "target_object": "schools",
        "target_columns": ["district_code", "school_code"],
        "attribute_columns": ["school_name"],
        "scope": "domain",
    },
    "demographic": {
        "column": "demographic",
        "target_object": "demographics",
        "target_columns": ["demographic"],
        "attribute_columns": ["demographic_label", "demographic_category"],
        "scope": "global",
    },
    "county_fips": {
        "column": "county_fips",
        "target_object": "counties",
        "target_columns": ["county_fips"],
        "attribute_columns": ["county_name"],
        "scope": "global",
    },
    "tract_geoid": {
        "column": "tract_geoid",
        "target_object": "tracts",
        "target_columns": ["tract_geoid"],
        # Must equal the tracts dim's join-projected attribute set — only
        # tract_name; county_fips/county_name/land_area_sq_mi/population_2020
        # set join_projected: false on the dimension contract.
        "attribute_columns": ["tract_name"],
        "scope": "global",
    },
    "block_group_geoid": {
        "column": "block_group_geoid",
        "target_object": "block_groups",
        "target_columns": ["block_group_geoid"],
        # Must equal the block groups dim's join-projected attribute set —
        # only block_group_name (the rest set join_projected: false).
        "attribute_columns": ["block_group_name"],
        "scope": "global",
    },
    "place_fips": {
        "column": "place_fips",
        "target_object": "places",
        "target_columns": ["place_fips"],
        # Must equal the places dim's join-projected attribute set — only
        # place_name (the rest set join_projected: false).
        "attribute_columns": ["place_name"],
        "scope": "global",
    },
}

# Per-topic value invariants not derivable from the column declaration. SQL runs
# on DuckDB via `datacontract test`; {object} is the ODCS placeholder for the
# current object.
DOMAIN_QUALITY: dict[str, list[dict]] = {
    "attendance": [
        {
            "name": "absentee_tiers_partition_population",
            "description": (
                "Where num_students > 0, the three absentee tiers "
                "(<=5, 6-15, >15 days) "
                "partition the population and sum to 1.0 (+/-0.02)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE num_students > 0 "
                "AND five_or_fewer_days_absent_rate IS NOT NULL "
                "AND six_to_fifteen_days_absent_rate IS NOT NULL "
                "AND over_15_days_absent_rate IS NOT NULL "
                "AND ABS(five_or_fewer_days_absent_rate "
                "+ six_to_fifteen_days_absent_rate "
                "+ over_15_days_absent_rate - 1.0) > 0.02"
            ),
            "mustBe": 0,
        }
    ],
}


def clean(text: str | None) -> str:
    """Collapse whitespace and undouble ``%%`` for prose fields."""
    return re.sub(r"\s+", " ", (text or "").replace("%%", "%")).strip()


def _null_semantics(
    suppressed_to_null: bool,
    zero_is_real: bool,
    zero_is_real_from_year: int | None,
    zero_is_real_until_year: int | None = None,
) -> dict:
    """Build the served ``null_semantics`` custom property.

    ``zero_is_real_from_year`` expresses an era-dependent source: zeros are
    real from that year onward and may be suppression before it.
    ``zero_is_real_until_year`` is its mirror: zeros are real through that year
    and may be suppression (or a rounded small count) after it. When either is
    given, ``zero_is_real`` is forced False so a consumer that reads only the
    boolean errs on the cautious side. The two are mutually exclusive.
    """
    if zero_is_real_from_year is not None and zero_is_real_until_year is not None:
        raise ValueError(
            "null_semantics: pass zero_is_real_from_year OR "
            "zero_is_real_until_year, not both"
        )
    era_bound = (
        zero_is_real_from_year is not None or zero_is_real_until_year is not None
    )
    value: dict = {
        "suppressed_to_null": suppressed_to_null,
        "zero_is_real": bool(zero_is_real) and not era_bound,
    }
    if zero_is_real_from_year is not None:
        value["zero_is_real_from_year"] = int(zero_is_real_from_year)
    if zero_is_real_until_year is not None:
        value["zero_is_real_until_year"] = int(zero_is_real_until_year)
    return value


def column_role(name: str, logical_type: str) -> str:
    """Assign an explicit role to a fact column.

    Matches the registry's historical ``_classify_column`` logic exactly:
    ``year`` -> ``year``; the three FK columns -> ``fk_*``; numeric columns
    (``integer``/``number``) -> ``metric``; everything else -> ``categorical``.
    """
    if name == "year":
        return "year"
    if name in FK_ROLE:
        return FK_ROLE[name]
    if logical_type in ("integer", "number"):
        return "metric"
    return "categorical"


def derive_label(name: str) -> str:
    """Derive a Title Case human display name from a snake_case name.

    Mechanical and deterministic: split on ``_``; upper-case acronym tokens
    (:data:`LABEL_ACRONYMS`); expand a few unambiguous abbreviations
    (:data:`LABEL_EXPANSIONS`); keep minor words (:data:`LABEL_MINOR_WORDS`)
    lower-case unless first; leave pure-digit tokens as-is; otherwise
    capitalize. Used for both per-column labels and the topic title fallback;
    the transform may override either via a ``label`` key / ``title`` kwarg
    when the derived form reads wrong (e.g. ``rev_exp_type``).
    """
    tokens = [t for t in str(name).split("_") if t]
    out: list[str] = []
    for i, tok in enumerate(tokens):
        low = tok.lower()
        if low in LABEL_ACRONYMS:
            out.append(low.upper())
        elif low in LABEL_EXPANSIONS:
            out.append(LABEL_EXPANSIONS[low])
        elif tok.isdigit():
            out.append(tok)
        elif low in LABEL_MINOR_WORDS and i != 0:
            out.append(low)
        else:
            out.append(tok[:1].upper() + tok[1:])
    return " ".join(out) or str(name)


def detect_detail_levels(output_dir: Path) -> list[str]:
    """Discover detail levels from the gold ``year=*/*.parquet`` layout.

    Reads the basenames the transform just wrote under ``output_dir`` (the gold
    topic directory). Returns the subset of ``DETAIL_PRIORITY`` present, ordered
    by the default-pick priority so element 0 is the default detail level. A
    topic with no ``detail_level`` split writes a single ``data.parquet`` per
    year and therefore reports no detail levels.
    """
    found: set[str] = set()
    if output_dir.exists():
        for year_dir in output_dir.glob("year=*"):
            if not year_dir.is_dir():
                continue
            for parquet in year_dir.glob("*.parquet"):
                if parquet.stem in DETAIL_PRIORITY:
                    found.add(parquet.stem)
    return [d for d in DETAIL_PRIORITY if d in found]


def resolve_sub_topic(main_topic: str, topic: str) -> str:
    """Resolve a topic's ``sub_topic`` from ``topic-status.yaml`` or the ETL tree.

    The gold layout is flattened (``data/gold/{main}/{topic}``) and does not
    carry the sub_topic, so it is resolved from the authoritative
    ``topic-status.yaml`` key (``{main}/{sub}/{topic}``) with a fallback to
    scanning ``src/etl/{main}/*/{topic}/`` — the same resolution the standalone
    generator used. Raises if it cannot be determined, because the API registry
    requires a non-empty ``sub_topic``.
    """
    if STATUS_FILE.exists():
        status = yaml.safe_load(STATUS_FILE.read_text()) or {}
        for key in status.get("topics") or {}:
            parts = key.split("/")
            if len(parts) == 3 and parts[0] == main_topic and parts[2] == topic:
                return parts[1]
    main_dir = ETL_ROOT / main_topic
    if main_dir.exists():
        for sub_dir in sorted(main_dir.iterdir()):
            if sub_dir.is_dir() and (sub_dir / topic).is_dir():
                return sub_dir.name
    raise ValueError(
        f"could not resolve sub_topic for {main_topic}/{topic} "
        "(not in topic-status.yaml and not found under src/etl/)"
    )


def _validate_unit(col: dict[str, Any]) -> str | None:
    """Read and validate the authored ``unit`` key off a column dict.

    Returns the unit string (or ``None`` when the column declares no unit — that
    is a legitimately exempt column). Raises ``ValueError`` when:

    - the column still carries a legacy ``pct_scale`` key (renamed to ``unit``);
    - the ``unit`` value is not one of :data:`UNIT_VALUES`;
    - both ``value_min`` and ``value_max`` are given and ``value_min`` >
      ``value_max``;
    - the column's per-N scale cannot be told from its name
      (:func:`src.utils.rate_scale.rate_scale`): a ``rate_per_population`` /
      ``signed_rate_per_population`` whose name spells no ``per_1k`` /
      ``per_1000`` / ``per_100k`` factor, or a share spelling one.
    """
    # Safety net: a leftover pct_scale key means the transform wasn't migrated.
    # Fail loudly rather than silently dropping its range check.
    if "pct_scale" in col:
        raise ValueError(
            f"column {col.get('name')!r}: 'pct_scale' was renamed to 'unit' "
            "(use proportion/ratio); update the transform"
        )

    unit = col.get("unit")
    if unit is None:
        return None
    if unit not in UNIT_VALUES:
        raise ValueError(
            f"column {col.get('name')!r} has invalid unit {unit!r} "
            f"(allowed: {sorted(UNIT_VALUES)} or omit for exempt)"
        )

    vmin = col.get("value_min")
    vmax = col.get("value_max")
    if vmin is not None and vmax is not None and vmin > vmax:
        raise ValueError(
            f"column {col.get('name')!r} has value_min {vmin!r} > value_max {vmax!r}"
        )
    # The per-N factor lives in the name: a per-population rate must spell it
    # (pooled figures and the Poisson analysis read it there), and a share
    # must not spell one. See src/utils/rate_scale.py.
    if rate_scale(str(col.get("name") or ""), unit) is None:
        raise ValueError(
            f"column {col.get('name')!r} (unit {unit!r}): cannot tell its per-N "
            "scale from its name. A population-scaled rate spells it once "
            "(death_rate_per_100k, birth_rate_per_1k, er_visits_per_1000_"
            "beneficiaries); a proportion or ratio spells none"
        )
    return unit


def _validate_metric_component(col: dict[str, Any]) -> str | None:
    """Read and validate the authored ``metric_component`` key off a column dict.

    Returns ``"numerator"`` / ``"denominator"`` (or ``None`` when the column
    declares none). Raises ``ValueError`` when the value is not one of
    :data:`METRIC_COMPONENT_VALUES`, or when it is set on a column that is not a
    count (``unit`` not in :data:`COUNT_UNITS`) — a numerator/denominator of a
    rate is always a count (signed for a signed rate), and flagging the rate
    column itself is the common mistake to catch.
    """
    mc = col.get("metric_component")
    if mc is None:
        return None
    if mc not in METRIC_COMPONENT_VALUES:
        raise ValueError(
            f"column {col.get('name')!r} has invalid metric_component {mc!r} "
            f"(allowed: {sorted(METRIC_COMPONENT_VALUES)})"
        )
    if col.get("unit") not in COUNT_UNITS:
        raise ValueError(
            f"column {col.get('name')!r}: metric_component is only valid on a "
            f"count column (unit in {sorted(COUNT_UNITS)}), got "
            f"unit={col.get('unit')!r}"
        )
    return mc


def _range_check_for_unit(name: str, unit: str, vmin: Any, vmax: Any) -> dict | None:
    """Derive the range-check quality dict for a column from its ``unit``.

    Returns ``None`` when the unit implies no range check (e.g. ``currency``, or
    a ``score``/``rating`` without resolvable bounds). The check ``name`` for
    ``proportion``/``ratio``/``count`` is reused verbatim from the pre-rename
    emitter so already-marked topics churn minimally.
    """
    if unit == "proportion":
        return {
            "name": f"{name}_within_unit_interval",
            "description": f"{name} is a bounded proportion on the [0, 1] scale.",
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {name} IS NOT NULL "
                f"AND ({name} < 0 OR {name} > 1)"
            ),
            "mustBe": 0,
        }
    if unit in ("ratio", "count", "rate_per_population", "rate_per_area", "area"):
        kind = {
            "ratio": "ratio (>= 0; may legitimately exceed 1.0)",
            "count": "count (>= 0)",
            "rate_per_population": (
                "population-scaled rate (>= 0; events per N residents, "
                "e.g. per 100,000 — NOT on the 0-1 scale)"
            ),
            "rate_per_area": (
                "per-area rate (>= 0; e.g. people per square mile — NOT on "
                "the 0-1 scale)"
            ),
            "area": "land area (>= 0)",
        }[unit]
        return {
            "name": f"{name}_non_negative",
            "description": f"{name} is a {kind}.",
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {name} IS NOT NULL "
                f"AND {name} < 0"
            ),
            "mustBe": 0,
        }
    if unit in SIGNED_UNITS:
        # A net flow is legitimately negative, so there is no lower bound to
        # assert and no upper bound either: nothing to derive.
        return None
    if unit in ("score", "rating", "percentile"):
        lo, hi = vmin, vmax
        if unit == "percentile":
            lo = 0 if lo is None else lo
            hi = 100 if hi is None else hi
        if lo is None or hi is None:
            # A score/rating with no bounds gets no derived range check.
            return None
        return {
            "name": f"{name}_within_range",
            "description": f"{name} is within its declared [{lo}, {hi}] range.",
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {name} IS NOT NULL "
                f"AND ({name} < {lo} OR {name} > {hi})"
            ),
            "mustBe": 0,
        }
    # currency (and anything else) -> no derived range check.
    return None


def build_properties(columns: list[dict]) -> tuple[list[dict], list[dict]]:
    """Project the in-code column declaration to ODCS properties + quality SQL.

    Each ``col`` is the same dict shape the transforms author for
    ``write_data_dictionary``: ``name``, ``type``, ``description`` (optional),
    ``example`` (optional), ``nullable`` (optional, default True),
    ``validValues`` (optional), plus the new optional ``unit`` /
    ``value_min`` / ``value_max`` / ``null_meaning`` keys.
    """
    properties: list[dict] = []
    derived_quality: list[dict] = []

    # At-most-one key metric. (Exactly-one — i.e. that a table WITH metrics
    # declares one — is enforced in build_contract, where the grain and full
    # role classification are known, so low-level build_properties unit tests on
    # a single non-metric column stay valid.)
    key_metric_cols = [c["name"] for c in columns if c.get("key_metric")]
    if len(key_metric_cols) > 1:
        raise ValueError(
            f"multiple key_metric columns declared ({key_metric_cols}); "
            "exactly one allowed per fact table"
        )

    # The REST API filters a numeric metric with ``{metric}_min`` /
    # ``{metric}_max`` parameters, and every categorical column is a filter
    # parameter named after it, so no column may end in ``_min`` / ``_max`` or
    # take ``school`` (the school-pair filter) as its name.
    bad_names = sorted(
        c["name"]
        for c in columns
        if c["name"].endswith(("_min", "_max")) or c["name"] == "school"
    )
    if bad_names:
        raise ValueError(
            f"column name(s) {bad_names} collide with REST filter parameters: "
            "no column may end in _min or _max or be named 'school'"
        )

    for col in columns:
        name = col["name"]
        logical, physical = TYPE_MAP.get(col["type"], ("string", col["type"]))
        prop: dict = {
            "name": name,
            "logicalType": logical,
            "physicalType": physical,
            "required": not col.get("nullable", True),
        }
        if col.get("description"):
            prop["description"] = clean(col["description"])
        if "example" in col and col["example"] is not None:
            # Force-quote string examples so numeric-looking codes (e.g. the
            # zero-padded school_code '0189') emit quoted, matching the enum.
            prop["examples"] = [_quote_if_str(col["example"])]
        if name in KNOWN_FK:
            if name == "school_code":
                # Composite FK: the schools dimension PK is the pair
                # (district_code, school_code), so a single-column relationship
                # would invite an incorrect non-composite join from MCP/ODCS
                # consumers reading the property-level relationships block. Emit
                # BOTH key parts (the authoritative join is also in the
                # schema-object `foreign_keys` custom property).
                prop["relationships"] = [
                    {"to": "schools.district_code"},
                    {"to": "schools.school_code"},
                ]
            else:
                prop["relationships"] = [{"to": f"{KNOWN_FK[name]}.{name}"}]

        valid = col.get("validValues")
        # Promote the allowlist to the standard ODCS `enum` property field so
        # the API reads valid values as a first-class field instead of parsing
        # the quality SQL below. String values are force-quoted (see _QuotedStr)
        # so zero-padded codes like '08'/'09' emit quoted, consistent with the
        # rest of the enum and the quality SQL.
        if valid and logical == "string":
            # ODCS 3.2 (RFC 0033): each allowed value is an EnumValue object
            # keyed by `value`. Quoting rides on the scalar inside so
            # zero-padded codes still round-trip single-quoted.
            prop["enum"] = [{"value": _quote_if_str(v)} for v in valid]

        # Explicit column role (year/fk_*/categorical/metric) so the registry
        # never has to infer it at boot. ODCS-compliant custom property.
        custom_props = [
            {"property": "column_role", "value": column_role(name, logical)}
        ]
        # Human display name (Title Case). Auto-derived from the column name,
        # overridable via the column's ``label`` key when the derived form reads
        # wrong. Always emitted so every column carries a human label.
        custom_props.append(
            {"property": "label", "value": col.get("label") or derive_label(name)}
        )
        # Optional plain-language one-liner for human docs / dashboard search,
        # authored on the key metric and the key filter columns (others fall
        # back to the full ``description``). Not part of the schema hash.
        if col.get("short_description"):
            custom_props.append(
                {
                    "property": "short_description",
                    "value": clean(col["short_description"]),
                }
            )
        # Metric unit marker, authored in the transform. Omitted for exempt
        # columns. Mirrors the column_role custom-property pattern. RAISES if a
        # leftover `pct_scale` key is present (renamed to `unit`).
        unit = _validate_unit(col)
        vmin = col.get("value_min")
        vmax = col.get("value_max")
        if unit is not None:
            custom_props.append({"property": "unit", "value": unit})
            if vmin is not None:
                custom_props.append({"property": "value_min", "value": vmin})
            if vmax is not None:
                custom_props.append({"property": "value_max", "value": vmax})
        # Optional per-column null semantics override (what NULL means here).
        if col.get("null_meaning") is not None:
            # Served prose: same cleaner as description (undoubles ``%%``).
            custom_props.append(
                {"property": "null_meaning", "value": clean(col["null_meaning"])}
            )
        # Optional machine-readable jam-value listing: source-defined censored
        # codes PRESERVED in the data (e.g. ACS 250001 = "$250,000 or more").
        # Documentation-like (outside schema_hash, like null_meaning) so
        # consumers can special-case censored cells without prose-parsing.
        jam_values = col.get("jam_values")
        if jam_values is not None:
            if not isinstance(jam_values, list) or not all(
                isinstance(j, dict) and "value" in j and "meaning" in j
                for j in jam_values
            ):
                raise ValueError(
                    f"column {name!r}: jam_values must be a list of "
                    '{"value": ..., "meaning": ...} dicts'
                )
            custom_props.append(
                {
                    "property": "jam_values",
                    "value": [
                        {"value": j["value"], "meaning": clean(str(j["meaning"]))}
                        for j in jam_values
                    ],
                }
            )
        # Key-metric marker (authored on exactly one column). A non-metric (e.g.
        # categorical) key metric is allowed only with an explicit opt-in so the
        # unusual case is loud rather than a silent role mismatch.
        if col.get("key_metric"):
            role = column_role(name, logical)
            if role != "metric" and not col.get("key_metric_categorical"):
                raise ValueError(
                    f"column {name!r}: key_metric set on a non-metric column "
                    f"(role={role!r}); set key_metric_categorical=True to confirm "
                    "a categorical key metric"
                )
            custom_props.append({"property": "key_metric", "value": True})
        # Numerator/denominator of the key metric (count columns only).
        metric_component = _validate_metric_component(col)
        if metric_component is not None:
            custom_props.append(
                {"property": "metric_component", "value": metric_component}
            )
        # Total/"all" sentinel for enum columns: whether the allowlist carries an
        # aggregate total value and which one (e.g. ``all`` / ``total``). Derived
        # from the enum via the shared sentinel helper (the single source of
        # truth, mirrored in the dashboard). A grain-contributor categorical with
        # no total "cannot be aggregated" — consumers must pin a single value.
        if valid and logical == "string":
            total_value = find_sentinel([str(v) for v in valid])
            custom_props.append(
                {"property": "has_total", "value": total_value is not None}
            )
            if total_value is not None:
                custom_props.append(
                    {"property": "total_value", "value": _quote_if_str(total_value)}
                )
        prop["customProperties"] = custom_props

        if valid and logical == "string":
            quoted = ", ".join("'" + str(v).replace("'", "''") + "'" for v in valid)
            derived_quality.append(
                {
                    "name": f"{name}_in_allowed_values",
                    "description": (
                        f"{name} is one of the {len(valid)} canonical codes."
                    ),
                    "dimension": "conformity",
                    "query": (
                        f"SELECT COUNT(*) FROM {{object}} WHERE {name} IS NOT "
                        f"NULL AND {name} NOT IN ({quoted})"
                    ),
                    "mustBe": 0,
                }
            )

        # Range checks DERIVED from the per-column unit marker.
        if unit is not None:
            range_check = _range_check_for_unit(name, unit, vmin, vmax)
            if range_check is not None:
                derived_quality.append(range_check)

        properties.append(prop)
    return properties, derived_quality


def _unit_for_property(prop: dict) -> str | None:
    """Return the ``unit`` custom-property value for a projected property, if any."""
    for cp in prop.get("customProperties") or []:
        if cp.get("property") == "unit":
            return cp.get("value")
    return None


def derive_grain(
    properties: list[dict], exclude: frozenset[str] | set[str] = frozenset()
) -> list[str]:
    """Derive the logical row grain from projected properties, in declared order.

    Grain = ``year`` (if present) + present FK columns (district_code,
    school_code, demographic, in declared order) + all categorical columns, all
    classified via :func:`column_role` (the same function the emitter uses
    everywhere). The order is the property declaration order.

    ``exclude`` names are dropped from the grain even when their role would
    otherwise place them there. Use it (via a column's ``exclude_from_grain``
    key) for derived attribute categoricals that describe a row rather than
    identify it — e.g. a per-row status flag like ``ccrpi_flag`` /
    ``is_non_compliant`` that is functionally dependent on the real key and so
    is not a row-identity axis (and is NULL-bearing, making a NULL-in-PK odd).
    """
    grain: list[str] = []
    for prop in properties:
        if prop["name"] in exclude:
            continue
        role = column_role(prop["name"], prop.get("logicalType", ""))
        if role == "year" or role.startswith("fk_") or role == "categorical":
            grain.append(prop["name"])
    return grain


def detect_years(output_dir: Path) -> list[int]:
    """Discover the sorted list of years present from the gold ``year=*`` layout.

    Reads the ``year=YYYY`` partition dir names the transform just wrote under
    ``output_dir``. Used to emit machine-readable ``available_years`` /
    ``year_gaps`` custom properties so API/MCP query planners do not assume a
    contiguous range from ``year_range`` alone.
    """
    years: set[int] = set()
    if output_dir.exists():
        for year_dir in output_dir.glob("year=*"):
            if not year_dir.is_dir():
                continue
            raw = year_dir.name.split("=", 1)[1]
            try:
                years.add(int(raw))
            except ValueError:
                continue
    return sorted(years)


def _apply_primary_key(properties: list[dict], grain: list[str]) -> None:
    """Mark each grain property with native ``primaryKey`` + ``primaryKeyPosition``.

    Mutates ``properties`` in place. ``primaryKeyPosition`` is 1-based in grain
    order. ``required`` is intentionally NOT changed — FK columns stay nullable
    (they are NULL at higher aggregation levels); the primaryKey here is the
    logical cross-detail-level key, not a not-null constraint.
    """
    position = {name: i + 1 for i, name in enumerate(grain)}
    for prop in properties:
        if prop["name"] in position:
            prop["primaryKey"] = True
            prop["primaryKeyPosition"] = position[prop["name"]]


def _apply_grain_contributors(properties: list[dict], grain: list[str]) -> None:
    """Flag the grain columns that disaggregate the key metric.

    Mutates ``properties`` in place, appending a
    ``key_metric_grain_contributor: true`` custom property to each grain column
    that is neither ``year`` nor a geography identifier
    (:data:`GEOGRAPHY_GRAIN_COLUMNS`). These are exactly the demographic /
    categorical breakdown axes (``demographic``, ``test_component``,
    ``grade_level``, ...) — take their distinct values and no key-metric value is
    collapsed. Derived from the final grain, so it cannot drift from it and
    correctly excludes ``exclude_from_grain`` columns (already absent from grain).
    """
    contributors = set(grain) - {"year"} - GEOGRAPHY_GRAIN_COLUMNS
    for prop in properties:
        if prop["name"] in contributors:
            prop.setdefault("customProperties", []).append(
                {"property": "key_metric_grain_contributor", "value": True}
            )


def _custom_value(prop: dict, name: str) -> Any:
    """Return a projected property's custom-property value by name, else None."""
    for cp in prop.get("customProperties") or []:
        if cp.get("property") == name:
            return cp.get("value")
    return None


def _key_metric_name(properties: list[dict]) -> str | None:
    """Return the name of the column flagged ``key_metric``, if any."""
    for prop in properties:
        if _custom_value(prop, "key_metric") is True:
            return prop["name"]
    return None


def _granularity_sentence(
    grain: list[str], detail_levels: list[str] | None = None
) -> str:
    """Build the native ``dataGranularityDescription`` sentence from the grain.

    The "(geography columns are NULL at higher aggregation levels)" qualifier is
    only accurate when the topic actually publishes more than one detail level
    (so a row can be a state/district aggregate with NULL geography). For a
    single-detail-level topic (e.g. school-only) no higher aggregation level
    exists, so the qualifier is dropped to avoid misleading consumers.
    """
    if not grain:
        return "One row per record."
    base = "One row per " + ", ".join(grain)
    if detail_levels and len(detail_levels) >= 2:
        return base + " (geography columns are NULL at higher aggregation levels)."
    return base + "."


# Geography FK columns that are non-NULL at each detail level. Together with
# the geography columns actually present in a table, this derives the
# "X rows have NULL …" limitations prose for ANY level combination, including
# mixed county+district+tract topics.
_LEVEL_NON_NULL_GEO: dict[str, frozenset[str]] = {
    "states": frozenset(),
    "counties": frozenset({"county_fips"}),
    "districts": frozenset({"district_code"}),
    "tracts": frozenset({"tract_geoid"}),
    "block_groups": frozenset({"block_group_geoid"}),
    "places": frozenset({"place_fips"}),
    "schools": frozenset({"district_code", "school_code"}),
}

_LEVEL_LABELS: dict[str, str] = {
    "states": "State",
    "counties": "County",
    "districts": "District",
    "tracts": "Tract",
    "block_groups": "Block group",
    "places": "Place",
    "schools": "School",
}

# Deterministic listing order for geography columns in derived prose (matches
# the historical "district_code and school_code" ordering).
_GEO_COLUMN_ORDER: tuple[str, ...] = (
    "district_code",
    "school_code",
    "county_fips",
    "tract_geoid",
    "block_group_geoid",
    "place_fips",
)

# Coarse-to-fine sentence order (matches the historical State-then-District
# ordering).
_LEVEL_SENTENCE_ORDER: tuple[str, ...] = (
    "states",
    "counties",
    "places",
    "districts",
    "tracts",
    "block_groups",
    "schools",
)


def _prose_list(items: list[str]) -> str:
    """Join column names for prose: "a", "a and b", "a, b, and c"."""
    if len(items) <= 1:
        return "".join(items)
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return ", ".join(items[:-1]) + f", and {items[-1]}"


def _derive_limitations(
    detail_levels: list[str],
    suppressed_to_null: bool = True,
    geo_columns: set[str] | None = None,
    has_metrics: bool = True,
) -> str:
    """Derive accurate limitations prose from the topic's detail levels.

    ``suppressed_to_null`` controls the opening sentence: a topic whose source
    has no suppression (so a 0 is real and NULL never means "suppressed")
    should pass ``False`` to drop the misleading "Suppressed cells are NULL"
    line. ``has_metrics=False`` (a fact table with no metric columns, e.g. one
    whose outcome is a grain categorical) drops that line's "a 0 is a real
    reported value" clause: the table has no numbers. ``geo_columns`` is the
    set of geography FK columns present in the table (defaults to the union
    implied by the detail levels); each level's sentence names exactly the
    present columns that are NULL at that level. Topics needing fully custom
    prose pass an explicit ``limitations`` override upstream instead.
    """
    if suppressed_to_null:
        parts = ["Suppressed cells are NULL (not zero)."]
    elif has_metrics:
        parts = ["This source has no suppression; a 0 is a real reported value."]
    else:
        parts = ["This source has no suppression."]
    if geo_columns is None:
        geo_columns = set()
        for level in detail_levels:
            geo_columns |= _LEVEL_NON_NULL_GEO.get(level, frozenset())
    for level in _LEVEL_SENTENCE_ORDER:
        if level not in detail_levels:
            continue
        null_cols = [
            col
            for col in _GEO_COLUMN_ORDER
            if col in geo_columns and col not in _LEVEL_NON_NULL_GEO[level]
        ]
        if null_cols:
            parts.append(
                f"{_LEVEL_LABELS[level]} rows have NULL {_prose_list(null_cols)}."
            )
    if not detail_levels:
        parts.append("This table is not geography-partitioned.")
    return " ".join(parts)


def _derive_usage(properties: list[dict]) -> str:
    """Derive a usage sentence conditional on which FK columns exist."""
    names = {p["name"] for p in properties}
    joins: list[str] = []
    if "district_code" in names:
        joins.append("the districts dimension on district_code")
    if "school_code" in names:
        joins.append("the schools dimension on district_code + school_code")
    if "county_fips" in names:
        joins.append("the counties dimension on county_fips")
    if "tract_geoid" in names:
        joins.append("the tracts dimension on tract_geoid")
    if "block_group_geoid" in names:
        joins.append("the block groups dimension on block_group_geoid")
    if "place_fips" in names:
        joins.append("the places dimension on place_fips")
    if "demographic" in names:
        joins.append("the demographics dimension on demographic")
    sentences = ["Star-schema fact table."]
    if joins:
        sentences.append("Join " + "; ".join(joins) + ".")
    sentences.append("Read directly with DuckDB over Parquet.")
    return " ".join(sentences)


def _build_foreign_keys(properties: list[dict]) -> list[dict]:
    """Emit one FK descriptor per FK column present (for non-API consumers)."""
    names = {p["name"] for p in properties}
    return [
        FK_DESCRIPTORS[col]
        for col in (
            "district_code",
            "school_code",
            "county_fips",
            "tract_geoid",
            "block_group_geoid",
            "place_fips",
            "demographic",
        )
        if col in names and col in FK_DESCRIPTORS
    ]


# Roles whose ROWS a non_additive entry may declare overlapping (geography
# FKs, the demographic FK, categoricals); a metric-column entry declares an
# overlap with other metric columns instead.
_NON_ADDITIVE_ROW_ROLES = frozenset(
    {
        "fk_district",
        "fk_school",
        "fk_county",
        "fk_tract",
        "fk_block_group",
        "fk_place",
        "fk_demographic",
        "categorical",
    }
)
_NON_ADDITIVE_KEYS = frozenset(
    {"column", "reason", "metrics", "values", "with", "conditional", "overlap_share"}
)


def _build_non_additive(
    topic: str, properties: list[dict], declarations: list[dict] | None
) -> list[dict]:
    """Validate + normalize the author-declared ``non_additive`` entries.

    Row entries (a grain column): ``{"column", "reason", "metrics"?,
    "values"?}``: figures summed across two or more of the column's values
    (other than its total) count some members more than once. ``metrics``
    limits the overlap to those metric columns; ``values`` to those enum
    values (at least two, never the total). Metric entries: ``{"column",
    "reason", "with"}``: the metric overlaps each ``with`` metric in the same
    row, so the two must never be added. A row entry's ``"conditional":
    True`` says only some combinations of rows overlap and the rows do not
    show which (school zones of split-grade schools), so consumers state the
    overlap as a possibility, never as a fact about the rows shown; its
    ``"overlap_share": <proportion metric>`` names the column that does show
    it (each row's group share of summed members counted more than once, 0
    where none), so consumers state the overlap exactly where it is above 0
    and pool or sum only where it is 0. Raises on
    an unknown column/key, a missing reason, a duplicate column, or a key the
    column's role does not allow. Contract-level metadata, outside
    ``schema_hash``.
    """
    if not declarations:
        return []
    props = {p["name"]: p for p in properties}
    metrics = {
        n for n, p in props.items() if _custom_value(p, "column_role") == "metric"
    }
    out: list[dict] = []
    seen: set[str] = set()
    for i, decl in enumerate(declarations):
        where = f"topic {topic!r}: non_additive[{i}]"
        if not isinstance(decl, dict):
            raise ValueError(f"{where} must be a dict")
        unknown = sorted(set(decl) - _NON_ADDITIVE_KEYS)
        if unknown:
            raise ValueError(f"{where}: unknown key(s) {unknown}")
        column = decl.get("column")
        prop = props.get(column)
        if prop is None:
            raise ValueError(f"{where}: unknown column {column!r}")
        if column in seen:
            raise ValueError(f"{where}: column {column!r} declared twice")
        seen.add(column)
        reason = clean(decl.get("reason"))
        if not reason:
            raise ValueError(f"{where}: 'reason' is required (served prose)")
        role = _custom_value(prop, "column_role")
        entry: dict = {"column": column, "reason": reason}
        if role == "metric":
            others = decl.get("with")
            if not isinstance(others, list) or not others:
                raise ValueError(
                    f"{where}: a metric column needs 'with' (the metric columns "
                    "it overlaps in the same row)"
                )
            bad = [w for w in others if w not in metrics or w == column]
            if bad:
                raise ValueError(f"{where}: 'with' names non-metric columns {bad}")
            if any(
                k in decl for k in ("metrics", "values", "conditional", "overlap_share")
            ):
                raise ValueError(
                    f"{where}: 'metrics'/'values'/'conditional'/'overlap_share' "
                    "apply to row entries only"
                )
            entry["with"] = list(dict.fromkeys(others))
        elif role in _NON_ADDITIVE_ROW_ROLES:
            if "with" in decl:
                raise ValueError(f"{where}: 'with' applies to metric columns only")
            scope = decl.get("metrics")
            if scope is not None:
                if not isinstance(scope, list) or not scope:
                    raise ValueError(f"{where}: 'metrics' must be a non-empty list")
                bad = [m for m in scope if m not in metrics]
                if bad:
                    raise ValueError(f"{where}: 'metrics' names non-metrics {bad}")
                entry["metrics"] = list(dict.fromkeys(scope))
            values = decl.get("values")
            if values is not None:
                vals = list(dict.fromkeys(str(v) for v in values))
                allowed = {str(v) for v in enum_values(prop)}
                total = _custom_value(prop, "total_value")
                if len(vals) < 2:
                    raise ValueError(f"{where}: 'values' needs two or more values")
                if allowed and [v for v in vals if v not in allowed]:
                    raise ValueError(
                        f"{where}: 'values' not in the {column} enum: "
                        f"{[v for v in vals if v not in allowed]}"
                    )
                if total is not None and str(total) in vals:
                    raise ValueError(f"{where}: 'values' may not include the total")
                entry["values"] = [_quote_if_str(v) for v in vals]
            conditional = decl.get("conditional", False)
            if not isinstance(conditional, bool):
                raise ValueError(f"{where}: 'conditional' must be true or false")
            if conditional:
                entry["conditional"] = True
            share = decl.get("overlap_share")
            if share is not None:
                share_prop = props.get(share)
                if (
                    share not in metrics
                    or _custom_value(share_prop, "unit") != "proportion"
                ):
                    raise ValueError(
                        f"{where}: 'overlap_share' must name a proportion metric"
                    )
                entry["overlap_share"] = share
        else:
            raise ValueError(
                f"{where}: column {column!r} has role {role!r}; only geography/"
                "demographic FKs, categoricals, and metrics can be declared"
            )
        out.append(entry)
    return out


_PARTITION_KEYS = frozenset({"column", "share", "reason"})
# A derived partition check allows this much float drift in a group's summed
# shares (each share is a count over the group's total, so the true sum is 1).
PARTITION_SUM_TOLERANCE = 1e-6


def _build_partitions(
    topic: str,
    properties: list[dict],
    grain: list[str],
    declarations: list[dict] | None,
    non_additive_entries: list[dict],
) -> list[dict]:
    """Validate + normalize the author-declared ``partitions`` entries.

    Each ``{"column", "share", "reason"}`` says the grain categorical
    ``column`` has no total value because its values partition the whole:
    they never overlap and together they are every member, so within one
    group of the other grain columns the ``share`` metric (a ``proportion``:
    each value's count over the group's total) adds up to 1 across the
    column's values (OASIS's payers of a place's births). Consumers then show
    every value side by side by default instead of forcing one, and never
    sum or average the share across them. Raises on an unknown key, a column
    that is not an enum grain categorical, one with a total value, a share
    that is not a ``proportion`` metric, a missing reason, a column declared
    twice, or a ``non_additive`` entry on the same column that says its rows
    overlap for every metric or for some values. Contract-level metadata,
    outside ``schema_hash``.
    """
    if not declarations:
        return []
    props = {p["name"]: p for p in properties}
    key_metric = _key_metric_name(properties)
    numerator = next(
        (
            p["name"]
            for p in properties
            if _custom_value(p, "metric_component") == "numerator"
        ),
        None,
    )
    out: list[dict] = []
    seen: set[str] = set()
    for i, decl in enumerate(declarations):
        where = f"topic {topic!r}: partitions[{i}]"
        if not isinstance(decl, dict):
            raise ValueError(f"{where} must be a dict")
        if set(decl) != _PARTITION_KEYS:
            raise ValueError(
                f"{where}: needs exactly the keys {sorted(_PARTITION_KEYS)}"
            )
        column, share = decl["column"], decl["share"]
        prop = props.get(column)
        if (
            prop is None
            or _custom_value(prop, "column_role") != "categorical"
            or column not in grain
            or not prop.get("enum")
        ):
            raise ValueError(f"{where}: {column!r} is not an enum grain categorical")
        if (
            _custom_value(prop, "has_total") is True
            or _custom_value(prop, "total_value") is not None
        ):
            raise ValueError(
                f"{where}: {column!r} has a total value "
                f"({_custom_value(prop, 'total_value')!r}); a partition has none"
            )
        if column in seen:
            raise ValueError(f"{where}: column {column!r} declared twice")
        seen.add(column)
        share_prop = props.get(share)
        if (
            share_prop is None
            or _custom_value(share_prop, "column_role") != "metric"
            or _custom_value(share_prop, "unit") != "proportion"
        ):
            raise ValueError(f"{where}: share {share!r} must be a proportion metric")
        for na in non_additive_entries:
            if na["column"] != column or "with" in na:
                continue
            scoped = na.get("metrics") or []
            if (
                not scoped
                or "values" in na
                or (share == key_metric and numerator in scoped)
            ):
                raise ValueError(
                    f"{where}: non_additive says {column!r} values overlap, "
                    "which a partition's never do (scope it to the repeated "
                    "total's column)"
                )
        reason = clean(decl["reason"]) if isinstance(decl["reason"], str) else ""
        if not reason:
            raise ValueError(f"{where}: 'reason' is required (served prose)")
        out.append({"column": column, "share": share, "reason": reason})
    return out


def _partition_quality(entries: list[dict], grain: list[str]) -> list[dict]:
    """One derived check per partition: within each group of the other grain
    columns holding a share, the shares add up to 1 (within
    :data:`PARTITION_SUM_TOLERANCE`). Named ``<column>_shares_add_up_to_one``;
    a topic that authors a check of that name keeps its own instead."""
    checks: list[dict] = []
    for entry in entries:
        column, share = entry["column"], entry["share"]
        group = [g for g in grain if g != column]
        cols = ", ".join(group)
        inner = (
            f"SELECT {cols + ', ' if cols else ''}SUM({share}) AS s, "
            f"COUNT({share}) AS n FROM {{object}}"
            + (f" GROUP BY {cols}" if cols else "")
        )
        checks.append(
            {
                "name": f"{column}_shares_add_up_to_one",
                "description": (
                    f"{column} partitions the whole: within each "
                    f"{', '.join(group) or 'table'} group with a {share}, the "
                    f"{column} values' {share} add up to 1."
                ),
                "dimension": "consistency",
                "query": (
                    f"SELECT COUNT(*) FROM ({inner}) WHERE n > 0 AND "
                    f"ABS(s - 1) > {PARTITION_SUM_TOLERANCE}"
                ),
                "mustBe": 0,
            }
        )
    return checks


_POOLED_RATE_KEYS = frozenset({"column", "numerator", "denominator"})
# A pooled rate's parts are quantities that add across rows (people, dollars,
# square miles); the rate itself is anything else.
_POOLED_NUMERATOR_UNITS = frozenset({"count", "signed_count", "currency"})
_POOLED_DENOMINATOR_UNITS = frozenset({"count", "area"})
_ADDITIVE_UNITS = frozenset({"count", "signed_count", "area"})


def _build_pooled_rates(
    topic: str, properties: list[dict], declarations: list[dict] | None
) -> list[dict]:
    """Validate + normalize the author-declared ``pooled_rates`` entries.

    Each ``{"column", "numerator", "denominator"}`` says the rate metric
    ``column`` is ``numerator / denominator`` on every row, so several rows
    pool as ``SUM(numerator) / SUM(denominator)`` (a zone's people per square
    mile: SUM(num_population) / SUM(land_area_sq_mi)), never as an average of
    the rows' rates. The parts are metrics that add (numerator unit count,
    signed_count or currency; denominator count or area); the rate is a
    metric with any other declared unit. Raises on anything else, or a column
    declared twice. Contract-level metadata, outside ``schema_hash``.
    """
    if not declarations:
        return []
    props = {p["name"]: p for p in properties}
    units = {
        n: _custom_value(p, "unit")
        for n, p in props.items()
        if _custom_value(p, "column_role") == "metric"
    }
    out: list[dict] = []
    seen: set[str] = set()
    for i, decl in enumerate(declarations):
        where = f"topic {topic!r}: pooled_rates[{i}]"
        if not isinstance(decl, dict):
            raise ValueError(f"{where} must be a dict")
        if set(decl) != _POOLED_RATE_KEYS:
            raise ValueError(
                f"{where}: needs exactly the keys {sorted(_POOLED_RATE_KEYS)}"
            )
        names = [decl["column"], decl["numerator"], decl["denominator"]]
        unknown = [n for n in names if n not in units]
        if unknown:
            raise ValueError(f"{where}: not metric columns {unknown}")
        if len(set(names)) != 3:
            raise ValueError(f"{where}: column, numerator, denominator must differ")
        column, numerator, denominator = names
        if column in seen:
            raise ValueError(f"{where}: column {column!r} declared twice")
        seen.add(column)
        if units[column] is None or units[column] in _ADDITIVE_UNITS:
            raise ValueError(
                f"{where}: {column!r} (unit {units[column]!r}) is not a rate"
            )
        if units[numerator] not in _POOLED_NUMERATOR_UNITS:
            raise ValueError(
                f"{where}: numerator {numerator!r} needs unit "
                f"{sorted(_POOLED_NUMERATOR_UNITS)}"
            )
        if units[denominator] not in _POOLED_DENOMINATOR_UNITS:
            raise ValueError(
                f"{where}: denominator {denominator!r} needs unit "
                f"{sorted(_POOLED_DENOMINATOR_UNITS)}"
            )
        out.append(
            {"column": column, "numerator": numerator, "denominator": denominator}
        )
    return out


_POOLED_MIN_COUNT_KEYS = frozenset({"count", "reason"})


def _build_pooled_min_count(
    topic: str,
    properties: list[dict],
    pooled_entries: list[dict],
    declaration: dict | None,
) -> dict | None:
    """Validate + normalize the author-declared ``pooled_min_count``.

    ``{"count", "reason"}`` says the publisher withholds a rate resting on
    fewer than ``count`` events (OASIS: 1-4), so a pooled figure whose summed
    numerator is above 0 and below ``count`` is not given. It covers every
    pooled figure of the topic: the key metric's ``metric_component`` pair
    and each ``pooled_rates`` entry. ``count`` is a positive int, ``reason``
    one plain sentence; the topic must have a pooled figure, and every
    covered numerator must be an event count (unit ``count``). Contract-level
    metadata, outside ``schema_hash``.
    """
    if declaration is None:
        return None
    where = f"topic {topic!r}: pooled_min_count"
    if not isinstance(declaration, dict) or set(declaration) != _POOLED_MIN_COUNT_KEYS:
        raise ValueError(
            f"{where} needs exactly the keys {sorted(_POOLED_MIN_COUNT_KEYS)}"
        )
    count = declaration["count"]
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        raise ValueError(f"{where}: count must be a positive int")
    reason = (
        clean(declaration["reason"]) if isinstance(declaration["reason"], str) else ""
    )
    if not reason:
        raise ValueError(f"{where}: reason must be text")
    numerators = [e["numerator"] for e in pooled_entries]
    roles = {
        _custom_value(p, "metric_component"): p["name"]
        for p in properties
        if _custom_value(p, "metric_component") in ("numerator", "denominator")
    }
    if "numerator" in roles and "denominator" in roles:
        numerators.append(roles["numerator"])
    if not numerators:
        raise ValueError(
            f"{where}: the topic has no pooled figure (no pooled_rates entry "
            "and no metric_component numerator + denominator pair)"
        )
    units = {p["name"]: _custom_value(p, "unit") for p in properties}
    not_counts = sorted({n for n in numerators if units.get(n) != "count"})
    if not_counts:
        raise ValueError(
            f"{where}: covers numerators that are not event counts (unit "
            f"'count'): {not_counts}"
        )
    return {"count": count, "reason": reason}


_SERIES_BREAK_KEYS = frozenset({"year", "reason", "metrics"})


def _build_series_breaks(
    topic: str,
    properties: list[dict],
    declarations: list[dict] | None,
    available_years: list[int] | None,
) -> list[dict]:
    """Validate + normalize the author-declared ``series_breaks`` entries.

    Each ``{"year", "reason", "metrics"?}`` says figures from ``year`` on are
    not comparable with earlier years (a revised method, a new test, a changed
    count basis), so a trend must not run across the step from the year before
    ``year`` to ``year``. ``metrics`` limits the break to those metric columns
    (only ``num_tested`` changed basis); without it the break applies to every
    metric. ``year`` must be a year present in gold with an earlier year before
    it. Raises on anything else, or a year declared twice. Sorted by year;
    contract-level metadata, outside ``schema_hash``.
    """
    if not declarations:
        return []
    metric_cols = {
        p["name"] for p in properties if _custom_value(p, "column_role") == "metric"
    }
    years = sorted(set(available_years or []))
    out: list[dict] = []
    seen: set[int] = set()
    for i, decl in enumerate(declarations):
        where = f"topic {topic!r}: series_breaks[{i}]"
        if not isinstance(decl, dict):
            raise ValueError(f"{where} must be a dict")
        extra = set(decl) - _SERIES_BREAK_KEYS
        if extra or not {"year", "reason"} <= set(decl):
            raise ValueError(
                f"{where}: needs 'year' and 'reason' (optional 'metrics'); "
                f"unknown keys {sorted(extra)}"
            )
        year = decl["year"]
        if not isinstance(year, int) or isinstance(year, bool):
            raise ValueError(f"{where}: year must be an int")
        if years and (year not in years or year == years[0]):
            raise ValueError(
                f"{where}: year {year} must be a gold year after the first "
                f"({years[0]}-{years[-1]})"
            )
        if year in seen:
            raise ValueError(f"{where}: year {year} declared twice")
        seen.add(year)
        reason = clean(decl["reason"]) if isinstance(decl["reason"], str) else ""
        if not reason:
            raise ValueError(f"{where}: reason must be text")
        entry: dict = {"year": year, "reason": reason}
        if "metrics" in decl:
            metrics = decl["metrics"]
            if not isinstance(metrics, list) or not metrics:
                raise ValueError(f"{where}: metrics must be a non-empty list")
            unknown = [m for m in metrics if m not in metric_cols]
            if unknown:
                raise ValueError(f"{where}: not metric columns {unknown}")
            entry["metrics"] = sorted(set(metrics))
        out.append(entry)
    return sorted(out, key=lambda e: e["year"])


_YEAR_WINDOW_KEYS = frozenset({"years", "overlapping"})


_SEARCH_ALIAS_LANGUAGES = ("en", "es")
_SEARCH_ALIAS_MAX_CHARS = 60
_SEARCH_ALIAS_MAX_PER_LANGUAGE = 20


def _build_search_aliases(topic: str, declaration: dict | None) -> dict | None:
    """Validate + normalize the author-declared ``search_aliases``.

    ``{"en": [...], "es": [...]}``: the everyday English and Spanish phrases
    people search by. Both languages are required (the site is bilingual);
    each phrase is non-empty text of at most 60 characters, at most 20 per
    language, and repeats (ignoring case) are dropped in order. Read only by
    dataset search; outside ``schema_hash``.
    """
    if declaration is None:
        return None
    where = f"topic {topic!r}: search_aliases"
    if not isinstance(declaration, dict) or set(declaration) != set(
        _SEARCH_ALIAS_LANGUAGES
    ):
        raise ValueError(
            f"{where} needs exactly the keys {list(_SEARCH_ALIAS_LANGUAGES)}"
        )
    out: dict[str, list[str]] = {}
    for lang in _SEARCH_ALIAS_LANGUAGES:
        phrases = declaration[lang]
        if not isinstance(phrases, list) or not phrases:
            raise ValueError(f"{where}[{lang!r}] must be a non-empty list of phrases")
        seen: set[str] = set()
        kept: list[str] = []
        for raw in phrases:
            if not isinstance(raw, str) or not clean(raw):
                raise ValueError(f"{where}[{lang!r}] holds an empty or non-text phrase")
            phrase = clean(raw)
            if len(phrase) > _SEARCH_ALIAS_MAX_CHARS:
                raise ValueError(
                    f"{where}[{lang!r}]: {phrase!r} is longer than "
                    f"{_SEARCH_ALIAS_MAX_CHARS} characters"
                )
            if phrase.casefold() not in seen:
                seen.add(phrase.casefold())
                kept.append(phrase)
        if len(kept) > _SEARCH_ALIAS_MAX_PER_LANGUAGE:
            raise ValueError(
                f"{where}[{lang!r}] has more than "
                f"{_SEARCH_ALIAS_MAX_PER_LANGUAGE} phrases"
            )
        out[lang] = kept
    return out


def _build_year_window(
    topic: str, declaration: dict | None, available_years: list[int] | None
) -> dict | None:
    """Validate + normalize the author-declared ``year_window``.

    ``{"years": N, "overlapping"?: bool}`` says every figure pools N calendar
    years and ``year`` is the window's END year (N=3: 2024 = 2022-2024). N is
    an int of at least 2. ``overlapping`` is read from the gold years: True
    when two published end years are less than N apart (CDC's rolling 3-year
    windows share two years), False for back-to-back windows or a single
    one; a declared value must match. Non-overlapping windows must step by a
    multiple of N (back to back, a whole window possibly missing), so
    ``year_gaps`` can name the missing windows. Without gold years the
    declared value (default False) is kept. Returns ``{"years",
    "overlapping"}``; contract-level metadata, outside ``schema_hash``.
    """
    if declaration is None:
        return None
    where = f"topic {topic!r}: year_window"
    if not isinstance(declaration, dict):
        raise ValueError(f"{where} must be a dict")
    extra = set(declaration) - _YEAR_WINDOW_KEYS
    if extra or "years" not in declaration:
        raise ValueError(
            f"{where}: needs 'years' (optional 'overlapping'); unknown keys "
            f"{sorted(extra)}"
        )
    n = declaration["years"]
    if not isinstance(n, int) or isinstance(n, bool) or n < 2:
        raise ValueError(f"{where}: years must be an int of at least 2")
    declared = declaration.get("overlapping")
    if declared is not None and not isinstance(declared, bool):
        raise ValueError(f"{where}: overlapping must be true or false")
    years = sorted(set(available_years or []))
    steps = [b - a for a, b in pairwise(years)]
    if not years:
        overlapping = bool(declared)
    else:
        overlapping = any(s < n for s in steps)
        if declared is not None and declared != overlapping:
            raise ValueError(
                f"{where}: declared overlapping={declared} but the gold end "
                f"years {years} {'do' if overlapping else 'do not'} overlap "
                f"as {n}-year windows"
            )
    if not overlapping and any(s % n for s in steps):
        raise ValueError(
            f"{where}: non-overlapping {n}-year windows must step by a "
            f"multiple of {n}; gold end years {years}"
        )
    return {"years": n, "overlapping": overlapping}


def _year_gaps(years_present: list[int], window: dict | None) -> list[int]:
    """The years a consumer would expect but gold lacks: every missing year
    between the first and last, or, for non-overlapping ``year_window``
    windows, every missing window END year on the N-year step (the years
    inside a published window are covered, not missing)."""
    present = set(years_present)
    step = window["years"] if window and not window["overlapping"] else 1
    return [
        y
        for y in range(years_present[0], years_present[-1] + 1, step)
        if y not in present
    ]


_IMPLICATION_KEYS = frozenset({"when", "implies", "excludes", "reason"})


def _enum_scalars(prop: dict) -> tuple[set[str], str | None]:
    """(enum values, total value) of an enum-bearing categorical property."""
    total = _custom_value(prop, "total_value")
    return {str(v) for v in enum_values(prop)}, (
        str(total) if total is not None else None
    )


def _build_value_implications(
    topic: str, properties: list[dict], declarations: list[dict] | None
) -> list[dict]:
    """Validate + normalize the author-declared ``value_implications``.

    Each entry ``{"when": {col: [values]}, "implies": {col: value},
    "excludes"?: {col: [values]}, "reason"}``: every row with one of the
    ``when`` values belongs to the ``implies`` value of each implied column,
    and never to an ``excludes`` value (``excludes`` columns must be implied
    columns). All columns are enum categoricals; no value is a total. Raises
    on anything else. Contract-level metadata, outside ``schema_hash``.
    """
    if not declarations:
        return []
    props = {p["name"]: p for p in properties}

    def enum_col(where: str, name: Any) -> tuple[set[str], str | None]:
        prop = props.get(name)
        if prop is None or _custom_value(prop, "column_role") != "categorical":
            raise ValueError(f"{where}: {name!r} is not a categorical column")
        values, total = _enum_scalars(prop)
        if not values:
            raise ValueError(f"{where}: {name!r} has no enum")
        return values, total

    def check_values(where: str, name: str, vals: list[str]) -> list[str]:
        allowed, total = enum_col(where, name)
        bad = [v for v in vals if v not in allowed or v == total]
        if bad:
            raise ValueError(f"{where}: {bad} are not non-total {name} enum values")
        return vals

    out: list[dict] = []
    for i, decl in enumerate(declarations):
        where = f"topic {topic!r}: value_implications[{i}]"
        if not isinstance(decl, dict):
            raise ValueError(f"{where} must be a dict")
        unknown = sorted(set(decl) - _IMPLICATION_KEYS)
        if unknown:
            raise ValueError(f"{where}: unknown key(s) {unknown}")
        when, implies = decl.get("when"), decl.get("implies")
        if not isinstance(when, dict) or len(when) != 1:
            raise ValueError(f"{where}: 'when' must map exactly one column")
        if not isinstance(implies, dict) or not implies:
            raise ValueError(f"{where}: 'implies' must map at least one column")
        ((w_col, w_vals),) = when.items()
        w_list = list(dict.fromkeys(str(v) for v in (w_vals or [])))
        if not w_list:
            raise ValueError(f"{where}: 'when' needs at least one value")
        check_values(where, w_col, w_list)
        entry: dict = {"when": {w_col: [_quote_if_str(v) for v in w_list]}}
        implied: dict = {}
        for col, value in implies.items():
            if col == w_col:
                raise ValueError(f"{where}: a column cannot imply itself")
            check_values(where, col, [str(value)])
            implied[col] = _quote_if_str(str(value))
        entry["implies"] = implied
        excludes = decl.get("excludes")
        if excludes is not None:
            if not isinstance(excludes, dict) or not excludes:
                raise ValueError(f"{where}: 'excludes' must be a non-empty dict")
            ex: dict = {}
            for col, vals in excludes.items():
                if col not in implied:
                    raise ValueError(
                        f"{where}: 'excludes' column {col!r} is not implied"
                    )
                v_list = list(dict.fromkeys(str(v) for v in (vals or [])))
                check_values(where, col, v_list)
                if str(implied[col]) in v_list or not v_list:
                    raise ValueError(
                        f"{where}: 'excludes' must list values other than the "
                        "implied one"
                    )
                ex[col] = [_quote_if_str(v) for v in v_list]
            entry["excludes"] = ex
        reason = clean(decl.get("reason"))
        if not reason:
            raise ValueError(f"{where}: 'reason' is required (served prose)")
        entry["reason"] = reason
        out.append(entry)
    return out


def _latest_year_with_value(
    output_dir: Path | None, column: str, value: str, year_max: int
) -> int:
    """Latest gold year in which ``column == value`` has rows (else ``year_max``).

    A filtered example query must pair its filter value with a year that value
    actually covers: an era-bound enum value (e.g. a ``calendar_year`` edition
    ending a year before the ``fiscal_year`` edition) paired with the topic's
    global latest year yields a zero-row example. Scans only ``column`` +
    ``year`` from the gold the transform just wrote, so the result is
    deterministic for a given gold output. Falls back to ``year_max`` when no
    gold is available (``output_dir=None``) or the scan cannot resolve.
    """
    if output_dir is None:
        return year_max
    import polars as pl  # local: only transforms hit this path, and they have it

    try:
        latest = (
            pl.scan_parquet(str(output_dir / "year=*" / "*.parquet"))
            .filter(pl.col(column) == value)
            .select(pl.col("year").max())
            .collect()
            .item()
        )
    except Exception:  # noqa: BLE001 — malformed gold already fails validation
        return year_max
    return int(latest) if latest is not None else year_max


def _value_year_counts(
    output_dir: Path, column: str, metric_col: str | None
) -> dict[str, dict[int, tuple[int, int]]] | None:
    """Per-value, per-year row counts of ``column`` from the gold just written.

    One grouped scan per column: ``{value: {year: (rows, metric_rows)}}``,
    where ``rows`` counts every row carrying the value (all detail levels)
    and ``metric_rows`` those whose ``metric_col`` is non-null (equal to
    ``rows`` when ``metric_col`` is None). Returns ``None`` when the scan
    cannot resolve (malformed gold already fails validation).
    """
    import polars as pl  # local: only transforms hit this path, and they have it

    aggs = [pl.len().alias("rows")]
    if metric_col is not None:
        aggs.append(
            pl.col(metric_col).is_not_null().sum().cast(pl.Int64).alias("metric_rows")
        )
    try:
        df = (
            pl.scan_parquet(str(output_dir / "year=*" / "*.parquet"))
            .filter(pl.col(column).is_not_null())
            .group_by([column, "year"])
            .agg(*aggs)
            .collect()
        )
    except Exception:  # noqa: BLE001 — mirror _latest_year_with_value
        return None
    out: dict[str, dict[int, tuple[int, int]]] = {}
    for row in df.iter_rows(named=True):
        rows = int(row["rows"])
        metric_rows = int(row["metric_rows"]) if metric_col is not None else rows
        out.setdefault(str(row[column]), {})[int(row["year"])] = (rows, metric_rows)
    return out


def _coverage_entry(
    value: str, year_rows: dict[int, int], gold_years: list[int]
) -> dict[str, Any]:
    """One ``value_coverage`` entry from a value's ``{year: rows}`` counts.

    ``missing_years`` (only when non-empty) lists the years inside
    ``first_year``-``last_year`` that the topic's gold has rows for but this
    value has none (on the entry's basis): an era-bound value can skip years
    in the middle of its span (CCRPI progress publishes no ``demographic =
    'all'`` figure for 2020-2022, between 2019 and 2023). Years with no gold
    at all (a topic-wide ``year_gaps`` year) are never listed.
    """
    first, last = min(year_rows), max(year_rows)
    entry: dict[str, Any] = {
        "value": _quote_if_str(value),
        "first_year": first,
        "last_year": last,
        "rows": sum(year_rows.values()),
    }
    missing = [y for y in gold_years if first <= y <= last and y not in year_rows]
    if missing:
        entry["missing_years"] = missing
    return entry


def _entries_from_counts(
    counts: dict[str, dict[int, tuple[int, int]]],
    *,
    basis_metric: bool,
    gold_years: list[int],
) -> dict[str, dict]:
    """Coverage entries from :func:`_value_year_counts` output, on the metric
    basis (years with a non-null metric) or the row basis (row existence).
    A value with no year on the chosen basis gets no entry."""
    out: dict[str, dict] = {}
    for value, per_year in counts.items():
        year_rows = {
            y: (metric_rows if basis_metric else rows)
            for y, (rows, metric_rows) in per_year.items()
            if (metric_rows if basis_metric else rows) > 0
        }
        if year_rows:
            out[value] = _coverage_entry(value, year_rows, gold_years)
    return out


def _value_coverage_entries(
    output_dir: Path,
    column: str,
    metric_col: str | None,
    gold_years: list[int] | None = None,
) -> dict[str, dict] | None:
    """Per-value year coverage of ``column`` from the gold the transform wrote.

    For each distinct value, the first/last year it appears in, its row
    count, and (when ``gold_years`` is given) any ``missing_years`` inside
    that span. When ``metric_col`` is given, only rows where that metric is
    non-null count — a value can keep placeholder rows for years after its
    metric stopped being published, and a default pinned to it would look
    covered while answering nothing. ``rows`` spans all detail levels (it is
    only an ordering key). Returns ``None`` when the scan cannot resolve
    (malformed gold already fails validation).
    """
    counts = _value_year_counts(output_dir, column, metric_col)
    if counts is None:
        return None
    return _entries_from_counts(
        counts, basis_metric=metric_col is not None, gold_years=gold_years or []
    )


def _wants_value_coverage(prop: dict) -> bool:
    """Whether a property gets ``value_coverage``: every enum column a
    consumer pins to one value. That is each grain-contributor categorical
    (a no-total one is a required choice, a has-total one is pinned to its
    total) plus the demographic FK when it carries a total (pinned to
    ``'all'``): the required choices plus ``planning.total_pin_columns``."""
    if not prop.get("enum") or _custom_value(prop, "has_total") is None:
        return False
    role = _custom_value(prop, "column_role")
    if role == "categorical":
        return _custom_value(prop, "key_metric_grain_contributor") is True
    if role == "fk_demographic":
        return _custom_value(prop, "has_total") is True
    return False


def _apply_value_coverage(
    properties: list[dict], key_metric_col: str | None, output_dir: Path | None
) -> None:
    """Append per-enum-value year coverage to the columns consumers pin.

    Mutates ``properties`` in place, appending a ``value_coverage`` custom
    property — a list of ``{value, first_year, last_year, rows}`` (plus
    ``missing_years`` when the span has holes) in enum order — to each column
    :func:`_wants_value_coverage` selects. A no-total grain contributor must
    be pinned to a single value (required choices and nullable default
    pins), and an era-bound value chosen blindly zeroes out every year it
    does not cover. A has-total column is pinned to its total, and a total
    can be era-bound too (the growth model's across-grades ``grade_level =
    'all'`` exists only 2015-2019), as can its other values (a country first
    tabulated in 2022). Consumers need to know which years each value serves.

    Coverage counts years where the key metric is non-null (a value can keep
    rows after its metric stops being published); topics with a categorical
    or absent key metric fall back to row existence, as does a column whose
    metric-basis scan yields nothing. A has-total column also gets
    ``total_row_years``: the years its total value has rows at all, key
    metric or not, so a consumer can tell "no total row" from "total rows
    whose headline figure is blank" (retained_students' ``'all'`` never
    carries its key metric). Skipped entirely when ``output_dir`` is ``None``
    or the gold scan fails, so both properties are best-effort metadata —
    like ``available_years``, data-derived and not part of the schema hash.
    """
    if output_dir is None:
        return
    metric_basis = key_metric_col is not None and any(
        p["name"] == key_metric_col and _custom_value(p, "column_role") == "metric"
        for p in properties
    )
    gold_years = detect_years(output_dir)
    for prop in properties:
        if not _wants_value_coverage(prop):
            continue
        counts = _value_year_counts(
            output_dir, prop["name"], key_metric_col if metric_basis else None
        )
        if not counts:
            continue
        entries = _entries_from_counts(
            counts, basis_metric=metric_basis, gold_years=gold_years
        )
        if not entries and metric_basis:
            entries = _entries_from_counts(
                counts, basis_metric=False, gold_years=gold_years
            )
        ordered = [entries[str(v)] for v in enum_values(prop) if str(v) in entries]
        if not ordered:
            continue
        custom = prop.setdefault("customProperties", [])
        custom.append({"property": "value_coverage", "value": ordered})
        total = _custom_value(prop, "total_value")
        if _custom_value(prop, "has_total") is True and total is not None:
            custom.append(
                {
                    "property": "total_row_years",
                    "value": sorted(counts.get(str(total), {})),
                }
            )


def _build_example_queries(
    topic: str,
    properties: list[dict],
    year_max: int | None,
    default_detail: str | None,
    output_dir: Path | None = None,
) -> list[dict]:
    """Derive 2-3 deterministic example DuckDB queries from the topic shape.

    Deterministic by construction: uses ``year_max`` from the year range, the
    first FK example, and the first categorical example / first sorted enum
    value. Any query whose inputs are absent is skipped. Filtered examples
    pair the filter value with the latest gold year that value actually
    covers (see :func:`_latest_year_with_value`), so no derived example
    returns zero rows.
    """
    queries: list[dict] = []
    if year_max is None:
        return queries

    # 1. Latest year + default detail.
    detail_note = f", {default_detail} detail" if default_detail else ""
    queries.append(
        {
            "description": f"Latest year ({year_max}){detail_note}".rstrip(),
            "query": f"SELECT * FROM {topic} WHERE year = {year_max} LIMIT 100",
        }
    )

    # 2. Filter by a sample district_code (if present and carries an example).
    for prop in properties:
        if prop["name"] != "district_code":
            continue
        examples = prop.get("examples") or []
        if examples:
            val = examples[0]
            yr = _latest_year_with_value(output_dir, "district_code", val, year_max)
            queries.append(
                {
                    "description": f"District {val} in {yr}",
                    "query": (
                        f"SELECT * FROM {topic} WHERE district_code = '{val}' "
                        f"AND year = {yr} LIMIT 100"
                    ),
                }
            )
        break

    # 3. Filter by the first categorical column's example, else its first enum.
    for prop in properties:
        role = column_role(prop["name"], prop.get("logicalType", ""))
        if role != "categorical":
            continue
        col = prop["name"]
        examples = prop.get("examples") or []
        enum = enum_values(prop)
        if examples:
            val = examples[0]
        elif enum:
            val = sorted(enum)[0]
        else:
            break
        yr = _latest_year_with_value(output_dir, col, val, year_max)
        queries.append(
            {
                "description": f"Filter by {col} = {val}",
                "query": (
                    f"SELECT * FROM {topic} WHERE {col} = '{val}' "
                    f"AND year = {yr} LIMIT 100"
                ),
            }
        )
        break

    return queries


def _schema_hash(properties: list[dict], grain: list[str]) -> str:
    """Deterministic sha256 over the projected schema shape.

    Canonical structure: one entry per property in declared order =
    ``[name, logicalType, physicalType, required, column_role, unit_or_null,
    sorted(enum or [])]``, plus the grain list at the end. No timestamps, no set
    iteration (enums sorted), property order is the deterministic authored order.
    A description-only change does NOT alter the hash; a rename or type change
    does.
    """
    canonical: list = []
    for prop in properties:
        canonical.append(
            [
                prop["name"],
                prop.get("logicalType"),
                prop.get("physicalType"),
                bool(prop.get("required", False)),
                column_role(prop["name"], prop.get("logicalType", "")),
                _unit_for_property(prop),
                # Values only: the 3.2 object wrapper is representation, not
                # schema, so migrating it must not move any contract hash.
                sorted(enum_values(prop)),
            ]
        )
    canonical.append(grain)
    blob = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def build_contract(
    main_topic: str,
    sub_topic: str,
    topic: str,
    *,
    description: str,
    title: str,
    summary: str,
    columns: list[dict],
    source: str | None,
    source_url: str | None,
    update_frequency: str | None,
    year_range: tuple[int, int] | list[int] | None,
    detail_levels: list[str],
    limitations: str | None = None,
    usage: str | None = None,
    example_queries: list[dict] | None = None,
    suppressed_to_null: bool = True,
    zero_is_real: bool = True,
    zero_is_real_from_year: int | None = None,
    zero_is_real_until_year: int | None = None,
    quality_checks: list[dict] | None = None,
    available_years: list[int] | None = None,
    dependent_filters: list[dict] | None = None,
    version: str = "1.0.0",
    output_dir: Path | None = None,
    default_detail: str | None = None,
    non_additive: list[dict] | None = None,
    partitions: list[dict] | None = None,
    value_implications: list[dict] | None = None,
    year_meaning: str | None = None,
    pooled_rates: list[dict] | None = None,
    limitations_extra: str | None = None,
    tags: list[str] | None = None,
    series_breaks: list[dict] | None = None,
    year_window: dict | None = None,
    pooled_min_count: dict | None = None,
    search_aliases: dict | None = None,
) -> dict:
    """Build the full ODCS contract document for one topic.

    Pure projection from the in-code declaration. All additions over the legacy
    contract are additive custom properties (or the native ODCS ``primaryKey`` /
    ``primaryKeyPosition`` / ``dataGranularityDescription`` fields), except the
    ``pct_scale``->``unit`` rename.

    Optional ``limitations`` / ``usage`` / ``example_queries`` overrides, when
    given, are used verbatim (limitations/usage cleaned) instead of the derived
    prose / queries.

    ``suppressed_to_null`` (default True) sets the ``null_semantics`` custom
    property and the derived-limitations opening sentence; pass ``False`` for a
    source with no suppression so the contract does not claim NULL means
    "suppressed". ``zero_is_real`` / ``zero_is_real_from_year`` /
    ``zero_is_real_until_year`` set whether a published 0 is a true zero
    (always, from a year onward, or through a year; see ``_null_semantics``).
    ``quality_checks`` is a list of extra raw-SQL quality dicts
    (same shape as :data:`DOMAIN_QUALITY` entries) authored per-topic in the
    transform and appended to the object quality. ``available_years``, when
    given, emits machine-readable ``available_years`` + derived ``year_gaps``
    custom properties so consumers do not assume a contiguous ``year_range``.
    ``version`` is the contract semver (default ``1.0.0``); bump the minor for
    additive/backward-compatible schema changes (e.g. tightening a column to
    ``required``) and the major for breaking ones.

    ``default_detail`` overrides the served default detail level (normally
    ``DETAIL_PRIORITY``-finest present). Census topics pass ``"counties"`` so
    unpinned MCP/Data Talk queries don't default to ~2,800 tract rows per
    year. Must be one of the detected detail levels.

    ``non_additive`` / ``value_implications`` are author-declared,
    contract-level custom properties (see the module docstring), validated
    against the column declaration and kept outside ``schema_hash``.
    ``partitions`` (optional) declares no-total grain categoricals whose
    values partition the whole (see :func:`_build_partitions`); each gets a
    derived sum-to-1 check unless authored. Also outside ``schema_hash``.
    ``year_meaning`` (optional, non-empty when given) says what ``year``
    labels when it is not when the figures were measured; also outside
    ``schema_hash``. ``pooled_rates`` (optional) declares rate metrics that
    pool across rows as a ratio of sums (see :func:`_build_pooled_rates`);
    also outside ``schema_hash``.

    ``limitations_extra`` (optional) is appended after the DERIVED limitations
    prose, for a topic whose derived text is right but incomplete; a topic
    with a custom ``limitations`` writes its caveats there instead, so passing
    both raises. ``tags`` (optional) are extra lowercase tags after the derived
    ones (a former publisher name a reader may still search by).
    ``series_breaks`` (optional) declares years from which figures are not
    comparable with earlier years (see :func:`_build_series_breaks`); also
    outside ``schema_hash``. ``year_window`` (optional) says every figure
    pools N years named by the window's end year (see
    :func:`_build_year_window`); also outside ``schema_hash``, and it shapes
    ``year_gaps`` for non-overlapping windows. ``pooled_min_count``
    (optional) is the publisher's small-count rule for pooled figures (see
    :func:`_build_pooled_min_count`); also outside ``schema_hash``.
    """
    # Human-facing topic metadata (required): a Title Case display ``title`` and
    # a one-line plain-language ``summary`` for the website docs + dashboard
    # search. Authored in the transform; the emitter refuses to ship a contract
    # without them so every served topic is human-discoverable.
    title_text = clean(title)
    summary_text = clean(summary)
    if not title_text:
        raise ValueError(
            f"topic {topic!r}: 'title' is required (human-readable display name)"
        )
    if not summary_text:
        raise ValueError(
            f"topic {topic!r}: 'summary' is required "
            "(one-line plain-language description)"
        )

    properties, derived_quality = build_properties(columns)
    if default_detail is None:
        default_detail = detail_levels[0] if detail_levels else None
    elif default_detail not in detail_levels:
        raise ValueError(
            f"topic {topic!r}: default_detail {default_detail!r} is not one of "
            f"the detected detail levels {detail_levels}"
        )

    # #4 grain / logical primary key (auto-derived, mutates properties in place).
    # Columns flagged ``exclude_from_grain`` (derived attribute flags) are kept
    # out of the grain/PK even though their role would otherwise include them.
    grain_exclude = {c["name"] for c in columns if c.get("exclude_from_grain")}
    grain = derive_grain(properties, grain_exclude)
    _apply_primary_key(properties, grain)
    # Flag the key metric's disaggregation axes (auto-derived from the grain).
    _apply_grain_contributors(properties, grain)

    # Exactly-one key metric: any fact table with metric columns must name its
    # single headline metric. (At-most-one is enforced upstream in
    # build_properties; here we also require at-least-one when metrics exist.)
    key_metric_col = _key_metric_name(properties)
    metric_cols = [
        p["name"] for p in properties if _custom_value(p, "column_role") == "metric"
    ]
    if metric_cols and key_metric_col is None:
        raise ValueError(
            f"topic {topic!r}: a fact table with metric columns ({metric_cols}) "
            'must declare exactly one key_metric (set "key_metric": True on the '
            "single headline metric column)"
        )
    # Per-enum-value year coverage on the columns consumers must pin to one
    # value (data-derived, like available_years; not part of the schema hash).
    _apply_value_coverage(properties, key_metric_col, output_dir)
    # Author-declared additivity + value-implication metadata (validated
    # against the declared columns; outside the schema hash).
    non_additive_entries = _build_non_additive(topic, properties, non_additive)
    partition_entries = _build_partitions(
        topic, properties, grain, partitions, non_additive_entries
    )
    implication_entries = _build_value_implications(
        topic, properties, value_implications
    )
    year_meaning_text = clean(year_meaning) if year_meaning is not None else ""
    if year_meaning is not None and not year_meaning_text:
        raise ValueError(f"topic {topic!r}: year_meaning, when given, must be text")
    pooled_entries = _build_pooled_rates(topic, properties, pooled_rates)
    alias_entry = _build_search_aliases(topic, search_aliases)
    break_entries = _build_series_breaks(
        topic, properties, series_breaks, available_years
    )
    window_entry = _build_year_window(topic, year_window, available_years)
    min_count_entry = _build_pooled_min_count(
        topic, properties, pooled_entries, pooled_min_count
    )

    object_quality: list[dict] = [
        {
            "name": "non_empty",
            "description": "The dataset has at least one row.",
            "dimension": "completeness",
            "query": "SELECT COUNT(*) FROM {object}",
            "mustBeGreaterThan": 0,
        }
    ]
    object_quality += derived_quality
    object_quality += DOMAIN_QUALITY.get(topic, [])
    # Per-topic semantic checks authored in the transform (subset/formula/
    # functional-dependency invariants the column declaration can't express).
    # Their descriptions are served prose too - run them through the same
    # cleaner as column descriptions so a ``%%`` escape never ships.
    object_quality += [
        {**q, "description": clean(q["description"])}
        if isinstance(q.get("description"), str)
        else q
        for q in (quality_checks or [])
    ]
    # Each partition's shares add up to 1 (derived; an authored check of the
    # same name, e.g. a stricter one, is kept instead).
    authored_names = {q.get("name") for q in object_quality}
    object_quality += [
        q
        for q in _partition_quality(partition_entries, grain)
        if q["name"] not in authored_names
    ]
    # ODCS quality.type defaults to `library`; raw-SQL checks MUST declare
    # `type: sql` or the CLI silently skips them. Put `type` first.
    object_quality = [
        ({"type": "sql", **q} if "query" in q and "type" not in q else q)
        for q in object_quality
    ]

    yr = year_range or [None, None]
    year_max = yr[1] if isinstance(yr[1], int) else None

    # #6 limitations + usage prose (derived unless overridden). The derived
    # geography-nulling sentences name exactly the geography FK columns the
    # table actually carries (education district-only topics still carry an
    # always-NULL school_code, so it is correctly named there).
    geo_columns = {p["name"] for p in properties if p["name"] in FK_ROLE} - {
        "demographic"
    }
    if limitations is not None and limitations_extra is not None:
        raise ValueError(
            f"topic {topic!r}: pass limitations_extra only with derived "
            "limitations; add the text to the custom limitations instead"
        )
    limitations_text = (
        clean(limitations)
        if limitations is not None
        # `or None`: a table with detail levels but no declared geography
        # columns falls back to the level-implied column set.
        else _derive_limitations(
            detail_levels,
            suppressed_to_null,
            geo_columns or None,
            has_metrics=bool(metric_cols),
        )
    )
    if limitations_extra is not None:
        extra_text = clean(limitations_extra)
        if not extra_text:
            raise ValueError(
                f"topic {topic!r}: limitations_extra, when given, must be text"
            )
        limitations_text = f"{limitations_text} {extra_text}".strip()
    usage_text = clean(usage) if usage is not None else _derive_usage(properties)

    # #9 example queries (derived unless overridden; output_dir grounds the
    # filtered examples in years the filter value actually covers).
    examples = (
        example_queries
        if example_queries is not None
        else _build_example_queries(
            topic, properties, year_max, default_detail, output_dir
        )
    )

    # #7 self-describing layout.
    path_template = f"{main_topic}/{topic}/year={{year}}/{{detail}}.parquet"

    # Top-level custom properties: provenance + deterministic schema hash, plus
    # machine-readable year coverage (available_years + derived year_gaps) when
    # the caller supplied the years present in gold, so consumers do not assume
    # ``year_range`` is contiguous.
    top_custom_props: list[dict] = [
        # Human-facing topic metadata first (display name + scannable one-liner).
        {"property": "title", "value": title_text},
        {"property": "summary", "value": summary_text},
        {"property": "source", "value": source},
        {"property": "source_url", "value": source_url},
        {"property": "update_frequency", "value": update_frequency},
        {"property": "year_range", "value": f"{yr[0]}-{yr[1]}"},
        # #8 deterministic schema hash (no timestamps; sorted enums).
        {"property": "schema_hash", "value": _schema_hash(properties, grain)},
    ]
    if available_years:
        years_present = sorted(set(available_years))
        gaps = _year_gaps(years_present, window_entry)
        top_custom_props.append({"property": "available_years", "value": years_present})
        top_custom_props.append({"property": "year_gaps", "value": gaps})

    # Schema-object custom properties: API routing inputs + the new semantics
    # for MCP/LLM consumers (grain, null semantics, layout, foreign keys, etc.).
    schema_custom_props = [
        {"property": "sub_topic", "value": sub_topic},
        {"property": "detail_levels", "value": detail_levels},
        {"property": "default_detail", "value": default_detail},
        {"property": "grain", "value": grain},
        # Schema-object pointer to the headline metric (one-lookup resolution for
        # MCP/LLM consumers). Omitted only for the degenerate metric-less case.
        *(
            [{"property": "key_metric", "value": key_metric_col}]
            if key_metric_col is not None
            else []
        ),
        {
            "property": "null_semantics",
            "value": _null_semantics(
                suppressed_to_null,
                zero_is_real,
                zero_is_real_from_year,
                zero_is_real_until_year,
            ),
        },
        {"property": "partition_columns", "value": ["year"]},
        {"property": "path_template", "value": path_template},
        {"property": "foreign_keys", "value": _build_foreign_keys(properties)},
        {"property": "example_queries", "value": examples},
        # Paired-filter groups (author-declared): each {primary, dependent, note?}
        # marks a dependent categorical only meaningful alongside its primary
        # (e.g. rev_exp_subcategory needs rev_exp_category). Omitted when none.
        *(
            [{"property": "dependent_filter", "value": dependent_filters}]
            if dependent_filters
            else []
        ),
        # Where adding figures double-counts (overlapping rows or metric
        # columns) and which values imply another column's value. Omitted when
        # none are declared.
        *(
            [{"property": "non_additive", "value": non_additive_entries}]
            if non_additive_entries
            else []
        ),
        # A no-total grain column whose values partition the whole (each
        # value's share; the shares add up to 1). Omitted when none.
        *(
            [{"property": "partitions", "value": partition_entries}]
            if partition_entries
            else []
        ),
        *(
            [{"property": "value_implications", "value": implication_entries}]
            if implication_entries
            else []
        ),
        # What ``year`` labels when it is not when the figures were measured.
        *(
            [{"property": "year_meaning", "value": year_meaning_text}]
            if year_meaning_text
            else []
        ),
        # Rates that pool across rows as a ratio of sums (a zone's density).
        *(
            [{"property": "pooled_rates", "value": pooled_entries}]
            if pooled_entries
            else []
        ),
        # Years from which figures are not comparable with earlier years.
        *(
            [{"property": "series_breaks", "value": break_entries}]
            if break_entries
            else []
        ),
        # Each figure pools N years named by the window's end year.
        *([{"property": "year_window", "value": window_entry}] if window_entry else []),
        # The publisher's small-count rule for pooled figures.
        *(
            [{"property": "pooled_min_count", "value": min_count_entry}]
            if min_count_entry
            else []
        ),
        # The everyday EN/ES words people search for this dataset by.
        *(
            [{"property": "search_aliases", "value": alias_entry}]
            if alias_entry
            else []
        ),
    ]

    derived_tags = [
        main_topic,
        clean(source).lower().split("(")[0].strip() or "unknown",
        topic,
    ]
    extra_tags = [clean(t).lower() for t in (tags or [])]
    if any(not t for t in extra_tags):
        raise ValueError(f"topic {topic!r}: tags must be non-empty text")
    all_tags = list(dict.fromkeys(derived_tags + extra_tags))

    return {
        "apiVersion": "v3.2.0",
        "kind": "DataContract",
        "id": f"{main_topic}.{topic}",
        "name": topic,
        "version": version,
        "status": "active",
        "domain": main_topic,
        "tenant": "georgia-public-data",
        "description": {
            "purpose": clean(description),
            "usage": usage_text,
            "limitations": limitations_text,
        },
        "tags": all_tags,
        "servers": [
            {
                "server": "s3_gold",
                "type": "s3",
                "location": f"s3://georgia-data-gold/{main_topic}/{topic}/**/*.parquet",
                "format": "parquet",
            },
            {
                "server": "local_gold",
                "type": "local",
                # ODCS `local`-type servers require `path` (+ `format`); only
                # `s3`/object-store servers use `location`. Using `location`
                # here fails `datacontract lint` ("servers[1] must contain
                # ['path']").
                "path": f"data/gold/{main_topic}/{topic}/**/*.parquet",
                "format": "parquet",
            },
        ],
        "schema": [
            {
                "name": topic,
                "logicalType": "object",
                "physicalType": "parquet",
                "physicalName": topic,
                "description": (
                    f"{topic} fact table, year-partitioned Parquet "
                    "(split by detail level where present)."
                ),
                # Native ODCS grain description (human sentence).
                "dataGranularityDescription": _granularity_sentence(
                    grain, detail_levels
                ),
                # Detail levels + sub_topic + the new semantics are API/MCP
                # inputs ODCS has no native field for; encoded as custom props.
                "customProperties": schema_custom_props,
                "properties": properties,
                "quality": object_quality,
            }
        ],
        "customProperties": top_custom_props,
    }


def contract_path_for(main_topic: str, topic: str) -> Path:
    """Return the git-tracked contract path for a topic."""
    return CONTRACTS_DIR / main_topic / f"{topic}.odcs.yaml"


def write_contract(
    output_dir: Path,
    *,
    name: str,
    description: str,
    title: str,
    summary: str,
    columns: list[dict],
    source: str | None = None,
    source_url: str | None = None,
    update_frequency: str | None = "annual",
    year_range: tuple[int, int] | list[int] | None = None,
    limitations: str | None = None,
    usage: str | None = None,
    example_queries: list[dict] | None = None,
    suppressed_to_null: bool = True,
    zero_is_real: bool = True,
    zero_is_real_from_year: int | None = None,
    zero_is_real_until_year: int | None = None,
    quality_checks: list[dict] | None = None,
    dependent_filters: list[dict] | None = None,
    version: str = "1.0.0",
    default_detail: str | None = None,
    non_additive: list[dict] | None = None,
    partitions: list[dict] | None = None,
    value_implications: list[dict] | None = None,
    year_meaning: str | None = None,
    pooled_rates: list[dict] | None = None,
    limitations_extra: str | None = None,
    tags: list[str] | None = None,
    series_breaks: list[dict] | None = None,
    year_window: dict | None = None,
    pooled_min_count: dict | None = None,
    search_aliases: dict | None = None,
) -> Path:
    """Emit the ODCS contract for a topic to ``contracts/{main}/{topic}.odcs.yaml``.

    Called at transform time (via ``write_data_dictionary``). Derives the topic
    identity from ``output_dir`` (``data/gold/{main}/{topic}``), the detail
    levels and the years present from the gold the transform just wrote under
    ``output_dir``, and the ``sub_topic`` from ``topic-status.yaml`` / the ETL
    tree.

    Args:
        output_dir: Gold topic directory the transform just wrote
            (e.g. ``data/gold/education/act_scores``).
        name: Topic name (e.g. ``act_scores``); must equal the gold dir name.
        description: Dataset description (the contract ``purpose``).
        title: Required Title Case human display name (e.g. ``"High School
            Graduation Rates"``) — the contract ``title`` custom property.
        summary: Required one-line plain-language description (≈≤150 chars) for
            website docs + dashboard search — the contract ``summary`` property.
        columns: In-code column declaration (the same dicts authored for
            ``write_data_dictionary``), each optionally carrying ``unit`` /
            ``value_min`` / ``value_max`` / ``null_meaning`` /
            ``exclude_from_grain``.
        source / source_url / update_frequency / year_range: topic-level metadata.
        limitations / usage / example_queries: optional overrides used verbatim
            instead of the derived prose / queries.
        suppressed_to_null: False for a source with no suppression (drives
            null_semantics + derived limitations).
        quality_checks: extra per-topic raw-SQL quality dicts appended to the
            contract's object quality.
        non_additive / value_implications: author-declared additivity and
            value-implication metadata (see ``build_contract``).
        partitions: no-total grain categoricals whose values partition the
            whole, each with its proportion share (see ``build_contract``).
        year_meaning: what ``year`` labels when it is not when the figures
            were measured (see ``build_contract``).
        pooled_rates: rate metrics that pool across rows as SUM(numerator) /
            SUM(denominator) (see ``build_contract``).
        limitations_extra / tags / series_breaks: text appended to derived
            limitations, extra tags, and years from which figures are not
            comparable with earlier ones (see ``build_contract``).
        year_window: every figure pools N years named by the window's end
            year (see ``build_contract``).
        pooled_min_count: the publisher's small-count rule for pooled
            figures, ``{"count", "reason"}`` (see ``build_contract``).
        search_aliases: the everyday EN/ES phrases people search for the
            dataset by, ``{"en": [...], "es": [...]}`` (see ``build_contract``).
        version: contract semver (default ``1.0.0``); bump the minor for
            additive schema changes (e.g. a column tightened to ``required``).

    Returns:
        Path to the written contract file.
    """
    resolved = output_dir.resolve()
    topic = resolved.name
    main_topic = resolved.parent.name
    sub_topic = resolve_sub_topic(main_topic, topic)
    detail_levels = detect_detail_levels(output_dir)
    available_years = detect_years(output_dir)

    contract = build_contract(
        main_topic,
        sub_topic,
        topic,
        description=description,
        title=title,
        summary=summary,
        columns=columns,
        source=source,
        source_url=source_url,
        update_frequency=update_frequency,
        year_range=year_range,
        detail_levels=detail_levels,
        limitations=limitations,
        usage=usage,
        example_queries=example_queries,
        suppressed_to_null=suppressed_to_null,
        zero_is_real=zero_is_real,
        zero_is_real_from_year=zero_is_real_from_year,
        zero_is_real_until_year=zero_is_real_until_year,
        quality_checks=quality_checks,
        available_years=available_years,
        dependent_filters=dependent_filters,
        version=version,
        output_dir=output_dir,
        default_detail=default_detail,
        non_additive=non_additive,
        partitions=partitions,
        value_implications=value_implications,
        year_meaning=year_meaning,
        pooled_rates=pooled_rates,
        limitations_extra=limitations_extra,
        tags=tags,
        series_breaks=series_breaks,
        year_window=year_window,
        pooled_min_count=pooled_min_count,
        search_aliases=search_aliases,
    )

    out = contract_path_for(main_topic, topic)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as fh:
        yaml.safe_dump(contract, fh, sort_keys=False, width=100, allow_unicode=True)
    return out


# =============================================================================
# Geometry topics (``kind: geometry`` in topic-status.yaml)
# =============================================================================

# Schema-object marker every geometry contract carries. Consumers that load
# fact contracts generically (the API registry, contract-consistency tests)
# skip contracts carrying it.
GEOMETRY_CONTRACT_KIND = "geometry"


def build_geometry_contract(
    main_topic: str,
    sub_topic: str,
    topic: str,
    *,
    description: str,
    title: str,
    summary: str,
    columns: list[dict],
    grain: list[str],
    geometry: dict,
    file_name: str,
    source: str | None,
    source_url: str | None,
    update_frequency: str | None,
    year_range: tuple[int, int] | list[int] | None,
    available_years: list[int] | None = None,
    companion_files: list[dict] | None = None,
    limitations: str | None = None,
    usage: str | None = None,
    quality_checks: list[dict] | None = None,
    version: str = "1.0.0",
    search_aliases: dict | None = None,
) -> dict:
    """Build the ODCS contract for a geometry table (one feature per row).

    A geometry table is not a fact table: it has no metrics and no key metric,
    and its row identity is author-declared (``grain``) rather than derived
    from column roles. The attribute columns reuse :func:`build_properties`
    (types, labels, enums, FK relationships, enum quality SQL); numeric
    attributes get ``column_role: attribute`` instead of ``metric``. The
    geometry column is ``physicalType: binary`` (WKB) with a ``geometry``
    custom property ``{encoding, crs, geometry_types}``; ODCS has no logical
    type for it, so none is emitted.

    ``file_name`` is the one Parquet file per ``year=`` partition that holds
    the table; ``companion_files`` lists other files in the same partition
    (``[{"file", "description", "columns"?}]``, e.g. a simplified display
    copy; ``columns`` is an optional ``[{"name", "description"}]`` list), named
    with a leading ``_`` so generic Parquet readers skip them.
    """
    title_text = clean(title)
    summary_text = clean(summary)
    if not title_text or not summary_text:
        raise ValueError(f"topic {topic!r}: 'title' and 'summary' are required")
    geom_cols = [c for c in columns if c.get("type") == "geometry"]
    if len(geom_cols) != 1:
        raise ValueError(
            f"topic {topic!r}: a geometry contract needs exactly one "
            f"'geometry'-typed column, found {len(geom_cols)}"
        )
    for key in ("encoding", "crs", "geometry_types"):
        if key not in geometry:
            raise ValueError(f"topic {topic!r}: geometry spec is missing {key!r}")
    attr_cols = [c for c in columns if c.get("type") != "geometry"]
    for col in attr_cols:
        if col.get("key_metric") or col.get("metric_component"):
            raise ValueError(
                f"column {col['name']!r}: geometry tables have no key metric"
            )
    properties, derived_quality = build_properties(attr_cols)
    for prop in properties:
        for cp in prop.get("customProperties") or []:
            if cp.get("property") == "column_role" and cp.get("value") == "metric":
                cp["value"] = "attribute"

    geom_col = geom_cols[0]
    properties.append(
        {
            "name": geom_col["name"],
            "physicalType": "binary",
            "required": not geom_col.get("nullable", False),
            "description": clean(geom_col.get("description", "")),
            "customProperties": [
                {"property": "column_role", "value": "geometry"},
                {"property": "label", "value": geom_col.get("label") or "Geometry"},
                {"property": "geometry", "value": copy.deepcopy(geometry)},
            ],
        }
    )
    names = [p["name"] for p in properties]
    unknown = [g for g in grain if g not in names]
    if unknown:
        raise ValueError(f"topic {topic!r}: grain names unknown columns {unknown}")
    _apply_primary_key(properties, grain)

    grain_sql = ", ".join(grain)
    object_quality: list[dict] = [
        {
            "name": "non_empty",
            "description": "The dataset has at least one row.",
            "dimension": "completeness",
            "query": "SELECT COUNT(*) FROM {object}",
            "mustBeGreaterThan": 0,
        },
        {
            "name": "grain_unique",
            "description": f"Rows are unique on ({grain_sql}).",
            "dimension": "uniqueness",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT {grain_sql} FROM {{object}} "
                f"GROUP BY {grain_sql} HAVING COUNT(*) > 1)"
            ),
            "mustBe": 0,
        },
        *derived_quality,
        *[
            {**q, "description": clean(q["description"])}
            if isinstance(q.get("description"), str)
            else q
            for q in (quality_checks or [])
        ],
    ]
    object_quality = [
        ({"type": "sql", **q} if "query" in q and "type" not in q else q)
        for q in object_quality
    ]

    yr = year_range or [None, None]
    top_custom_props: list[dict] = [
        {"property": "title", "value": title_text},
        {"property": "summary", "value": summary_text},
        {"property": "source", "value": source},
        {"property": "source_url", "value": source_url},
        {"property": "update_frequency", "value": update_frequency},
        {"property": "year_range", "value": f"{yr[0]}-{yr[1]}"},
        {"property": "schema_hash", "value": _schema_hash(properties, grain)},
    ]
    if available_years:
        top_custom_props.append(
            {"property": "available_years", "value": sorted(set(available_years))}
        )
    schema_custom_props: list[dict] = [
        {"property": "sub_topic", "value": sub_topic},
        {"property": "contract_kind", "value": GEOMETRY_CONTRACT_KIND},
        {"property": "grain", "value": grain},
        {"property": "geometry", "value": copy.deepcopy(geometry)},
        {"property": "partition_columns", "value": ["year"]},
        {
            "property": "path_template",
            "value": f"{main_topic}/{topic}/year={{year}}/{file_name}",
        },
        {"property": "foreign_keys", "value": _build_foreign_keys(properties)},
    ]
    if companion_files:
        schema_custom_props.append(
            {
                "property": "companion_files",
                "value": [
                    {
                        "file": f["file"],
                        "description": clean(f["description"]),
                        **(
                            {
                                "columns": [
                                    {
                                        "name": c["name"],
                                        "description": clean(c["description"]),
                                    }
                                    for c in f["columns"]
                                ]
                            }
                            if f.get("columns")
                            else {}
                        ),
                    }
                    for f in companion_files
                ],
            }
        )
    alias_entry = _build_search_aliases(topic, search_aliases)
    if alias_entry:
        schema_custom_props.append({"property": "search_aliases", "value": alias_entry})

    return {
        "apiVersion": "v3.2.0",
        "kind": "DataContract",
        "id": f"{main_topic}.{topic}",
        "name": topic,
        "version": version,
        "status": "active",
        "domain": main_topic,
        "tenant": "georgia-public-data",
        "description": {
            "purpose": clean(description),
            "usage": clean(usage) if usage else "",
            "limitations": clean(limitations) if limitations else "",
        },
        "tags": [main_topic, "geometry", topic],
        "servers": [
            {
                "server": "s3_gold",
                "type": "s3",
                "location": f"s3://georgia-data-gold/{main_topic}/{topic}/year=*/{file_name}",
                "format": "parquet",
            },
            {
                "server": "local_gold",
                "type": "local",
                "path": f"data/gold/{main_topic}/{topic}/year=*/{file_name}",
                "format": "parquet",
            },
        ],
        "schema": [
            {
                "name": topic,
                "logicalType": "object",
                "physicalType": "parquet",
                "physicalName": topic,
                "description": (
                    f"{topic} geometry table: one feature per row, GeoParquet "
                    f"({geometry['encoding']}, {geometry['crs']}), one "
                    f"{file_name} per year partition."
                ),
                "dataGranularityDescription": ("One row per " + ", ".join(grain) + "."),
                "customProperties": schema_custom_props,
                "properties": properties,
                "quality": object_quality,
            }
        ],
        "customProperties": top_custom_props,
    }


def is_geometry_contract(contract: dict) -> bool:
    """True when ``contract`` is a geometry-table contract (not a fact table)."""
    for obj in contract.get("schema") or []:
        for cp in obj.get("customProperties") or []:
            if cp.get("property") == "contract_kind":
                return cp.get("value") == GEOMETRY_CONTRACT_KIND
    return False


def write_geometry_contract(output_dir: Path, **kwargs: Any) -> Path:
    """Emit a geometry contract to ``contracts/{main}/{topic}.odcs.yaml``.

    ``output_dir`` is the gold topic directory (``data/gold/{main}/{topic}``);
    the remaining keyword arguments are those of :func:`build_geometry_contract`
    (``available_years`` is derived from the ``year=`` partitions when absent).
    """
    resolved = output_dir.resolve()
    topic = resolved.name
    main_topic = resolved.parent.name
    sub_topic = resolve_sub_topic(main_topic, topic)
    kwargs.setdefault("available_years", detect_years(output_dir))
    contract = build_geometry_contract(main_topic, sub_topic, topic, **kwargs)
    out = contract_path_for(main_topic, topic)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w") as fh:
        yaml.safe_dump(contract, fh, sort_keys=False, width=100, allow_unicode=True)
    return out

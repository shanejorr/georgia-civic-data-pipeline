"""Emit ODCS v3.2.0 data contracts for the gold dimension tables.

This module is the dimension-table sibling of
``src/utils/contract_emitter.py`` (which emits the per-topic *fact* contracts).
Where the fact emitter projects a transform's in-code column declaration, the
dimension schemas are small and known, so each dimension contract's schema is
authored *in-code here* (the enum vocabularies are derived live from the build
scripts' code constants — ``DISTRICT_TYPE_RULES`` / ``DISTRICT_TYPE_OVERRIDES`` /
``HARDCODED_DISTRICTS`` for ``district_type`` and ``DEMOGRAPHIC_CATEGORIES`` for
``demographic_category`` — so they never drift from the live data).

Each dimension contract:

- declares the dimension's columns as ODCS ``properties`` with a per-property
  ``customProperties.column_role`` of ``key`` (a primary-key column) or
  ``attribute`` (a non-key column), and native ``primaryKey`` /
  ``primaryKeyPosition`` on the key columns;
- carries schema-object custom properties ``entity_kind: dimension``,
  ``scope: domain|global`` and ``physical_basename`` — and DELIBERATELY OMITS
  ``sub_topic`` / ``detail_levels`` / ``default_detail`` so the API's fact-topic
  loader never mistakes a dimension contract for a topic;
- emits a ``non_empty`` quality check plus one ``{col}_in_allowed_values`` SQL
  check per enumerated column, mirroring the fact emitter (every check carries
  ``type: sql`` so ``datacontract test`` does not silently skip it);
- carries a deterministic top-level ``schema_hash`` custom property (same
  canonicalization style as the fact emitter — sorted enums, no timestamps).

The contracts live at:

- ``contracts/education/_dimensions/districts.odcs.yaml``
- ``contracts/education/_dimensions/schools.odcs.yaml``
- ``contracts/_dimensions/demographics.odcs.yaml``
- ``contracts/_dimensions/counties.odcs.yaml``
- ``contracts/_dimensions/tracts.odcs.yaml``
- ``contracts/_dimensions/block_groups.odcs.yaml``
- ``contracts/_dimensions/places.odcs.yaml``
- ``contracts/_dimensions/place_counties.odcs.yaml``

They are NOT yet read by the REST API (the registry wires them in a later
phase); they exist so FK targets resolve to real machine-readable schemas and
so MCP/LLM consumers can discover the cross-dataset link key and demographics
semantics.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import yaml

from src.utils.contract_emitter import TYPE_MAP, _build_search_aliases, clean
from src.utils.sentinels import enum_values

REPO = Path(__file__).resolve().parents[2]
CONTRACTS_DIR = REPO / "contracts"

# S3 bucket + local root for the gold layer (mirrors the fact emitter's
# servers). Dimension parquets live under these roots.
S3_GOLD_BUCKET = "georgia-data-gold"
LOCAL_GOLD_ROOT = "data/gold"

# The everyday EN/ES phrases people search for each lookup table by (schema
# custom property search_aliases; read only by dataset search).
DIMENSION_SEARCH_ALIASES: dict[str, dict[str, list[str]]] = {
    "districts": {
        "en": [
            "school district list",
            "district directory",
            "district codes",
            "district addresses",
            "district locations",
            "former district names",
            "district ID lookup",
            "district types",
            "school systems",
            "RESA list",
        ],
        "es": [
            "lista de distritos escolares",
            "directorio de distritos",
            "códigos de distrito",
            "direcciones de distritos",
            "ubicación de distritos",
            "nombres anteriores",
            "tipos de distrito",
            "sistemas escolares",
            "búsqueda de distrito",
        ],
    },
    "schools": {
        "en": [
            "school directory",
            "list of schools",
            "school addresses",
            "school codes",
            "school phone numbers",
            "school websites",
            "charter schools",
            "NCES school ID",
            "former school names",
            "school locations",
        ],
        "es": [
            "directorio de escuelas",
            "lista de escuelas",
            "direcciones de escuelas",
            "códigos de escuela",
            "teléfonos de escuelas",
            "sitios web escolares",
            "escuelas chárter",
            "ubicación de escuelas",
            "nombres anteriores",
            "nivel escolar",
        ],
    },
    "counties": {
        "en": [
            "county codes",
            "county FIPS",
            "FIPS codes",
            "list of counties",
            "county names",
            "county lookup",
            "county ID numbers",
        ],
        "es": [
            "códigos de condado",
            "códigos FIPS",
            "FIPS de condado",
            "lista de condados",
            "nombres de condados",
            "búsqueda de condado",
            "números de condado",
        ],
    },
    "demographics": {
        "en": [
            "demographic groups",
            "demographic categories",
            "demographic codes",
            "race categories",
            "race and ethnicity",
            "ethnic groups",
            "subgroup codes",
            "group labels",
            "demographic labels",
            "racial groups",
        ],
        "es": [
            "grupos demográficos",
            "categorías demográficas",
            "códigos demográficos",
            "categorías de raza",
            "raza y etnia",
            "grupos étnicos",
            "códigos de subgrupos",
            "etiquetas de grupos",
            "grupos raciales",
        ],
    },
    "tracts": {
        "en": [
            "census tracts",
            "census tract list",
            "tract GEOID",
            "tract codes",
            "tract names",
            "tract lookup",
            "census tract numbers",
            "tract land area",
            "tract population",
        ],
        "es": [
            "tramos censales",
            "sectores censales",
            "tractos censales",
            "lista de tramos censales",
            "códigos GEOID",
            "códigos de tramo",
            "nombres de tramos",
            "búsqueda de tramo",
            "población por tramo",
            "área de tramo",
        ],
    },
    "places": {
        "en": [
            "list of cities",
            "cities and towns",
            "municipalities",
            "city codes",
            "place FIPS codes",
            "city land area",
            "which county is a city in",
            "incorporated cities",
        ],
        "es": [
            "lista de ciudades",
            "ciudades y pueblos",
            "municipios",
            "códigos de ciudades",
            "área de la ciudad",
            "en qué condado está una ciudad",
            "ciudades incorporadas",
        ],
    },
    "place_counties": {
        "en": [
            "cities in a county",
            "counties a city is in",
            "city county lookup",
            "cities spanning counties",
            "share of city in each county",
        ],
        "es": [
            "ciudades de un condado",
            "condados de una ciudad",
            "ciudad y condado",
            "ciudades en varios condados",
            "parte de la ciudad en cada condado",
        ],
    },
    "block_groups": {
        "en": [
            "census block groups",
            "block group codes",
            "block group GEOID",
            "block group lookup",
            "list of block groups",
            "block group population",
            "block group households",
            "housing units",
            "block group land area",
            "neighborhood areas",
        ],
        "es": [
            "grupos de bloques",
            "grupos de bloques censales",
            "bloques censales",
            "códigos GEOID",
            "población por bloque",
            "hogares por bloque",
            "unidades de vivienda",
            "viviendas por bloque",
            "millas cuadradas",
        ],
    },
}


def _property(
    name: str,
    col_type: str,
    *,
    role: str,
    required: bool,
    description: str,
    pk_position: int | None = None,
    enum: list[str] | None = None,
    examples: list[Any] | None = None,
    extra_custom_props: list[dict] | None = None,
    relationships: list[dict] | None = None,
    join_projected: bool = True,
) -> dict:
    """Build one ODCS property dict for a dimension column.

    Args:
        name: Column name.
        col_type: Source/arrow logical type key for :data:`TYPE_MAP`.
        role: ``key`` (primary-key column) or ``attribute`` (non-key column).
        required: Whether the column is NOT-NULL (``required: true``).
        description: Human-readable column description.
        pk_position: 1-based primary-key position; sets native ``primaryKey`` +
            ``primaryKeyPosition`` when given.
        enum: Allowed string values; promoted to the ODCS ``enum`` field.
        examples: Sample values (emitted as ``examples``).
        extra_custom_props: Additional per-property custom properties (e.g. the
            ``link_key`` descriptor on ``district_census_id``).
        relationships: ODCS property-level ``relationships`` entries (e.g. the
            schools dim's ``district_code`` -> ``districts.district_code`` FK).
        join_projected: Whether the API's fact-table dimension JOIN projects
            this attribute into fact-query output (``GoldQuery.add_dim_joins``).
            ``False`` (emitted as a ``join_projected`` custom property) keeps a
            directory/profile attribute servable via the dimension endpoints —
            and, when enum-bearing, still filterable via the semi-join filters —
            without bloating every fact response or colliding with the same
            attribute name on another joined dimension. Only ``False`` is
            emitted; absent means projected (the pre-existing default).

    Returns:
        An ODCS property dict.
    """
    logical, physical = TYPE_MAP.get(col_type, ("string", col_type))
    prop: dict = {
        "name": name,
        "logicalType": logical,
        "physicalType": physical,
        "required": required,
        "description": clean(description),
    }
    if examples:
        prop["examples"] = list(examples)
    if enum and logical == "string":
        # ODCS 3.2 (RFC 0033): allowed values are EnumValue objects.
        prop["enum"] = [{"value": v} for v in enum]
    if relationships:
        prop["relationships"] = list(relationships)

    custom_props: list[dict] = [{"property": "column_role", "value": role}]
    if not join_projected:
        custom_props.append({"property": "join_projected", "value": False})
    if extra_custom_props:
        custom_props.extend(extra_custom_props)
    prop["customProperties"] = custom_props

    if pk_position is not None:
        prop["primaryKey"] = True
        prop["primaryKeyPosition"] = pk_position
    return prop


def _enum_quality(properties: list[dict]) -> list[dict]:
    """Derive one ``{col}_in_allowed_values`` SQL check per enumerated column."""
    checks: list[dict] = []
    for prop in properties:
        enum = enum_values(prop)
        if not enum:
            continue
        name = prop["name"]
        quoted = ", ".join("'" + str(v).replace("'", "''") + "'" for v in enum)
        checks.append(
            {
                "name": f"{name}_in_allowed_values",
                "description": (f"{name} is one of the {len(enum)} canonical values."),
                "dimension": "conformity",
                "query": (
                    f"SELECT COUNT(*) FROM {{object}} WHERE {name} IS NOT NULL "
                    f"AND {name} NOT IN ({quoted})"
                ),
                "mustBe": 0,
            }
        )
    return checks


def _pk_quality(primary_key: list[str]) -> list[dict]:
    """Derive primary-key integrity checks: non-null per key column + uniqueness.

    Every dimension's headline guarantee is that its primary key uniquely
    identifies a row (composite for schools). These checks make that guarantee
    enforceable by ``datacontract test`` rather than relying on the build script.
    """
    checks: list[dict] = []
    for col in primary_key:
        checks.append(
            {
                "name": f"{col}_not_null",
                "description": f"Primary-key column {col} is never NULL.",
                "dimension": "completeness",
                "query": f"SELECT COUNT(*) FROM {{object}} WHERE {col} IS NULL",
                "mustBe": 0,
            }
        )
    cols = ", ".join(primary_key)
    pk_label = f"({cols})" if len(primary_key) > 1 else cols
    checks.append(
        {
            "name": "primary_key_unique",
            "description": (
                f"The primary key {pk_label} is unique (no duplicate rows)."
            ),
            "dimension": "uniqueness",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT {cols} FROM {{object}} "
                f"GROUP BY {cols} HAVING COUNT(*) > 1)"
            ),
            "mustBe": 0,
        }
    )
    return checks


def _schema_hash(properties: list[dict], primary_key: list[str]) -> str:
    """Deterministic sha256 over the dimension schema shape.

    Canonical structure mirrors the fact emitter's :func:`_schema_hash`: one
    entry per property in declared order =
    ``[name, logicalType, physicalType, required, column_role, sorted(enum or
    [])]``, plus the ordered primary-key list at the end. No timestamps, enums
    sorted, property order is the deterministic authored order.
    """
    canonical: list = []
    for prop in properties:
        role = next(
            (
                cp["value"]
                for cp in prop.get("customProperties", [])
                if cp.get("property") == "column_role"
            ),
            None,
        )
        canonical.append(
            [
                prop["name"],
                prop.get("logicalType"),
                prop.get("physicalType"),
                bool(prop.get("required", False)),
                role,
                # Values only: the 3.2 object wrapper is representation, not
                # schema, so migrating it must not move any contract hash.
                sorted(enum_values(prop)),
            ]
        )
    canonical.append(primary_key)
    blob = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def build_dimension_contract(
    *,
    dim_id: str,
    name: str,
    scope: str,
    domain: str,
    physical_basename: str,
    description: dict,
    tags: list[str],
    s3_location: str,
    local_path: str,
    schema_description: str,
    granularity: str,
    properties: list[dict],
    schema_custom_props: list[dict] | None = None,
    extra_quality: list[dict] | None = None,
    version: str = "1.0.0",
) -> dict:
    """Build the full ODCS contract document for one dimension table.

    Args:
        dim_id: Contract ``id`` (e.g. ``education._dimensions.districts``).
        name: Contract ``name`` and schema-object name (the dim basename).
        scope: ``domain`` (education-scoped dims) or ``global`` (shared dims).
        domain: ODCS ``domain`` (``education`` or ``shared``).
        physical_basename: The dim parquet basename (``districts`` / ``schools``
            / ``demographics``).
        description: ``{purpose, usage, limitations}`` description block.
        tags: Top-level tags.
        s3_location: S3 glob for the dim parquet.
        local_path: Local path for the dim parquet.
        schema_description: Schema-object description.
        granularity: ``dataGranularityDescription`` sentence.
        properties: Pre-built ODCS property dicts (see :func:`_property`).
        schema_custom_props: Extra schema-object custom properties to append
            after the routing/guard props (e.g. ``link_keys`` / ``semantics``).

    Returns:
        The ODCS contract document as a dict (ready for ``yaml.safe_dump``).
    """
    primary_key = [
        p["name"]
        for p in sorted(
            (p for p in properties if "primaryKeyPosition" in p),
            key=lambda p: p["primaryKeyPosition"],
        )
    ]

    object_quality: list[dict] = [
        {
            "name": "non_empty",
            "description": "The dimension has at least one row.",
            "dimension": "completeness",
            "query": "SELECT COUNT(*) FROM {object}",
            "mustBeGreaterThan": 0,
        }
    ]
    object_quality += _enum_quality(properties)
    # Primary-key integrity (non-null key columns + uniqueness of the PK).
    object_quality += _pk_quality(primary_key)
    # Per-dimension semantic checks (e.g. school_code shape, standard-district
    # Census coverage) authored at the call site.
    object_quality += list(extra_quality or [])
    # ODCS quality.type defaults to `library`; a raw-SQL check MUST declare
    # `type: sql` or `datacontract test` silently skips it. Put `type` first.
    object_quality = [
        ({"type": "sql", **q} if "query" in q and "type" not in q else q)
        for q in object_quality
    ]

    # Schema-object custom properties. THE GUARD + routing inputs: entity_kind /
    # scope / physical_basename. DELIBERATELY no sub_topic / detail_levels /
    # default_detail — their absence keeps the fact-topic loader from ever
    # parsing a dimension contract as a topic.
    object_custom_props: list[dict] = [
        {"property": "entity_kind", "value": "dimension"},
        {"property": "scope", "value": scope},
        {"property": "physical_basename", "value": physical_basename},
    ]
    if schema_custom_props:
        object_custom_props.extend(schema_custom_props)
    aliases = _build_search_aliases(name, DIMENSION_SEARCH_ALIASES.get(name))
    if aliases:
        object_custom_props.append({"property": "search_aliases", "value": aliases})

    return {
        "apiVersion": "v3.2.0",
        "kind": "DataContract",
        "id": dim_id,
        "name": name,
        "version": version,
        "status": "active",
        "domain": domain,
        "tenant": "georgia-public-data",
        "description": {
            "purpose": clean(description["purpose"]),
            "usage": clean(description["usage"]),
            "limitations": clean(description["limitations"]),
        },
        "tags": tags,
        "servers": [
            {
                "server": "s3_gold",
                "type": "s3",
                "location": s3_location,
                "format": "parquet",
            },
            {
                "server": "local_gold",
                "type": "local",
                "path": local_path,
                "format": "parquet",
            },
        ],
        "schema": [
            {
                "name": name,
                "logicalType": "object",
                "physicalType": "parquet",
                "physicalName": physical_basename,
                "description": clean(schema_description),
                "dataGranularityDescription": clean(granularity),
                "customProperties": object_custom_props,
                "properties": properties,
                "quality": object_quality,
            }
        ],
        "customProperties": [
            {"property": "schema_hash", "value": _schema_hash(properties, primary_key)},
        ],
    }


def write_dimension_contract(out_path: Path, contract: dict) -> Path:
    """Write a dimension contract to ``out_path`` (creating parent dirs)."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w") as fh:
        yaml.safe_dump(contract, fh, sort_keys=False, width=100, allow_unicode=True)
    return out_path


# --------------------------------------------------------------------------- #
# Per-dimension contract builders. Each reads the live code constants so the
# enum vocabularies never drift from the build scripts / demographics module.
# --------------------------------------------------------------------------- #


def _district_type_enum() -> list[str]:
    """Derive the ``district_type`` enum from the live build_dimensions constants.

    Union of ``{"standard"}`` (the prefix-rule fallback), every
    ``DISTRICT_TYPE_RULES`` value, every ``DISTRICT_TYPE_OVERRIDES`` value, and
    every ``HARDCODED_DISTRICTS`` type. Sorted for determinism.
    """
    from src.etl.education.build_dimensions import (
        DISTRICT_TYPE_OVERRIDES,
        DISTRICT_TYPE_RULES,
        HARDCODED_DISTRICTS,
    )

    types: set[str] = {"standard"}
    types.update(t for _, t in DISTRICT_TYPE_RULES)
    types.update(DISTRICT_TYPE_OVERRIDES.values())
    types.update(t for (_, _, t) in HARDCODED_DISTRICTS.values())
    return sorted(types)


def _school_year(year: str) -> str:
    """NCES file-name year -> school-year label (``"2526"`` -> ``"SY 2025-26"``)."""
    return f"SY 20{year[:2]}-{year[2:]}"


def _directory_years() -> tuple[str, str]:
    """(CCD directory, EDGE geocode) school-year labels of the dims' snapshot."""
    from src.etl.education.nces.download import CCD_YEAR, EDGE_YEAR

    return _school_year(CCD_YEAR), _school_year(EDGE_YEAR)


def _directory_source_note() -> str:
    """Prose shared by the two education dims' directory-attribute descriptions."""
    ccd, edge = _directory_years()
    return (
        f"Sourced from the NCES Common Core of Data (CCD) directory files, "
        f"{ccd}, with coordinates, county and locale from the NCES EDGE "
        f"geocode files, {edge} (data/bronze/education/nces/ccd_directory/). "
        "An entity the latest snapshot does not list as operating carries its "
        "last-known attributes from an earlier NCES year (SY 2003-04 on; "
        "directory_year says which); one no NCES file lists keeps NULL "
        "directory attributes."
    )


def _directory_year_property(entity: str) -> dict:
    """The ``directory_year`` property shared by both education dims."""
    ccd, edge = _directory_years()
    return _property(
        "directory_year",
        "int32",
        role="attribute",
        required=False,
        join_projected=False,
        description=(
            f"NCES school year the {entity}'s directory attributes describe, "
            "as its ending calendar year (2026 = SY 2025-26, the convention "
            "of the fact tables' year). The latest snapshot's year "
            f"({ccd}) when the snapshot lists the {entity} as operating; "
            "otherwise the last year an NCES CCD file listed it as operating "
            + (
                "and recorded a school level (a school's last operating year "
                "often reports no grades), else its last operating year "
                if entity == "school"
                else ""
            )
            + "(or, for one NCES never listed as operating, such as one "
            "scheduled to open, the last year it listed it at all). All of a "
            f"row's directory attributes come from that one year. Coordinates, "
            "county and locale come from the same year's NCES EDGE geocodes "
            f"from SY 2014-15 on (the snapshot year uses {edge}) and from "
            "the CCD universe file itself before; locale is NULL before "
            "SY 2006-07, when NCES used a metro-centric locale scheme that "
            "does not map onto city/suburb/town/rural. NULL when no NCES "
            "file from SY 2003-04 on lists the entity. Not tied to active, "
            "which reflects the latest snapshot only."
        ),
        examples=[2026],
    )


def _directory_address_properties(
    *, entity: str, with_phone_website: bool
) -> list[dict]:
    """The shared CCD directory address/location property block.

    All directory attributes are ``join_projected=False``: they are served by
    the dimension endpoints (and MCP ``get_dimension``/``describe_dimension``)
    but are NOT appended to fact-query output by the dimension JOIN — both to
    keep fact responses lean and because the same attribute names exist on both
    education dims (schools AND districts), which would otherwise emit
    duplicate output columns on school-grain topics that join both.
    """
    props = [
        _property(
            "street_address",
            "string",
            role="attribute",
            required=False,
            join_projected=False,
            description=(
                f"Physical/location street address of the {entity} (state "
                f"implicit -- all Georgia). {_directory_source_note()}"
            ),
            examples=["101 S Shannon Dr"],
        ),
        _property(
            "city",
            "string",
            role="attribute",
            required=False,
            join_projected=False,
            description=f"City of the {entity}'s physical address.",
            examples=["LaGrange"],
        ),
        _property(
            "zip",
            "string",
            role="attribute",
            required=False,
            join_projected=False,
            description=(
                f"5-digit ZIP code of the {entity}'s physical address "
                "(string; leading zeros preserved)."
            ),
            examples=["30241"],
        ),
    ]
    if with_phone_website:
        props += [
            _property(
                "phone",
                "string",
                role="attribute",
                required=False,
                join_projected=False,
                description=f"{entity.capitalize()} phone number, as published.",
                examples=["(706)883-1535"],
            ),
            _property(
                "website",
                "string",
                role="attribute",
                required=False,
                join_projected=False,
                description=(
                    f"{entity.capitalize()} website URL, as published in the "
                    "NCES CCD directory file. Sparsely populated (roughly 4 "
                    "in 10 Georgia schools report one)."
                ),
                examples=["http://www.statesborosteam.org"],
            ),
        ]
    props += [
        _property(
            "latitude",
            "float64",
            role="attribute",
            required=False,
            join_projected=False,
            description=f"Latitude of the {entity} (decimal degrees, WGS84).",
            examples=[33.068221],
        ),
        _property(
            "longitude",
            "float64",
            role="attribute",
            required=False,
            join_projected=False,
            description=f"Longitude of the {entity} (decimal degrees, WGS84).",
            examples=[-84.984392],
        ),
    ]
    return props


def _directory_quality(*, table: str) -> list[dict]:
    """Shared quality SQL for the CCD directory attributes (NULL-tolerant)."""
    from src.etl.education.nces.download import CCD_YEAR

    return [
        {
            "name": "county_fips_is_5_digit_ga",
            "description": (
                "Every non-null county_fips is a 5-digit Georgia county FIPS "
                "(prefix 13). Membership in the counties dimension is a hard "
                "gate in the dimension build."
            ),
            "dimension": "conformity",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL "
                "AND NOT regexp_matches(county_fips, '^13[0-9]{3}$')"
            ),
            "mustBe": 0,
        },
        {
            "name": "directory_year_in_range",
            "description": (
                "Every non-null directory_year is an NCES year the build "
                "reads: 2004 (SY 2003-04) through the latest snapshot."
            ),
            "dimension": "conformity",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE directory_year IS NOT NULL "
                "AND directory_year NOT BETWEEN 2004 AND "
                f"{2000 + int(CCD_YEAR[2:])}"
            ),
            "mustBe": 0,
        },
        {
            "name": "zip_is_5_digit",
            "description": "Every non-null zip is a 5-digit string.",
            "dimension": "conformity",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE zip IS NOT NULL "
                "AND NOT regexp_matches(zip, '^[0-9]{5}$')"
            ),
            "mustBe": 0,
        },
        {
            "name": "lat_long_inside_georgia",
            "description": (
                f"Every non-null {table} coordinate falls in a loose Georgia "
                "bounding box (lat 30-36, lon -86..-80)."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE "
                "(latitude IS NOT NULL AND latitude NOT BETWEEN 30 AND 36) "
                "OR (longitude IS NOT NULL AND longitude NOT BETWEEN -86 AND -80)"
            ),
            "mustBe": 0,
        },
    ]


def build_districts_contract() -> dict:
    """Build the education districts dimension contract."""
    district_types = _district_type_enum()
    ccd_year, edge_year = _directory_years()
    type_gloss = (
        "Values: standard (Census-matchable school district), state_charter "
        "(state-authorized charter, incl. legacy pre-782 charters), "
        "commission_charter (State Charter Schools Commission-authorized), "
        "state_school (799-prefix Georgia state schools -- Deaf/Blind), "
        "state_agency (state agency reporting education programs under a "
        "district code -- Depts. of Corrections/Juvenile Justice/Human "
        "Resources/Labor; no Census ID), state_special (state-managed "
        "pseudo-district aggregates, e.g. Residential Treatment Center), resa "
        "(Regional Educational Service Agency, 850-888 range; not a "
        "Census-matchable district)."
    )

    properties = [
        _property(
            "district_code",
            "string",
            role="key",
            required=True,
            pk_position=1,
            description=(
                "GOSA district code: 3-digit (zero-padded) for standard "
                "districts, 7-digit for charter districts. A small allowlist of "
                "non-numeric pseudo-district codes (e.g. RTC) is also permitted. "
                "Primary key; natural join key for every education fact table's "
                "district_code FK."
            ),
            examples=["601"],
        ),
        _property(
            "district_name",
            "string",
            role="attribute",
            required=False,
            description="District name in title case (latest name; no history).",
            examples=["Fulton County"],
        ),
        _property(
            "former_names",
            "string",
            role="attribute",
            required=False,
            join_projected=False,
            description=(
                "The district's previous name, where the build renamed it "
                "(DISTRICT_NAME_RENAMES in build_dimensions.py: the name the "
                "source files still carry); NULL for a district never renamed. "
                "Same format as the schools dimension's former_names (names "
                "joined with '; '). Name lookups (MCP resolve_entity, Data "
                "Talk) match it, so the old name still finds the district. Not "
                "joined into fact output."
            ),
            examples=["Brookhaven Innovation Academy"],
        ),
        _property(
            "district_census_id",
            "string",
            role="attribute",
            required=False,
            description=(
                "5-digit Census Bureau school-district code (e.g. 00060) for "
                "cross-dataset linking -- the value of the crosswalk's "
                "school_district column. This is a Census SCHOOL-DISTRICT code, "
                "NOT a county FIPS and NOT the 7-digit NCES LEA ID; a school "
                "district does not map 1:1 to a county. To reach county-level "
                "Census data, join through the crosswalk "
                "(school_district -> county FIPS). Charters and state schools "
                "are mapped to their host county's primary Census school "
                "district where known; NULL for RESAs, state agencies, "
                "state-special pseudo-districts, and any charter/state school "
                "without a host-county mapping. Sourced via "
                "src/utils/crosswalks.py."
            ),
            examples=["00060"],
            extra_custom_props=[
                {
                    "property": "link_key",
                    "value": {
                        "target": "census.school_district",
                        "via": "crosswalks.ga_census_crosswalk",
                        "note": (
                            "5-digit Census school-district code (NOT a county "
                            "FIPS). To link to county-level Census data, join "
                            "through the crosswalk school_district -> county "
                            "FIPS (a district is not 1:1 with a county). NULL "
                            "for RESAs, state agencies, state-special "
                            "pseudo-districts, and unmapped charters/state "
                            "schools."
                        ),
                    },
                }
            ],
        ),
        _property(
            "district_type",
            "string",
            role="attribute",
            required=False,
            enum=district_types,
            description=("Classification of the reporting entity. " + type_gloss),
            examples=["standard"],
        ),
        _property(
            "county_fips",
            "string",
            role="attribute",
            required=False,
            join_projected=False,
            description=(
                "5-digit county FIPS of the district's county (validated "
                "against the global counties dimension). Standard districts "
                "(county and city systems) carry their CCD LEA county; a "
                "charter or state-school district carries a county only when "
                "all of its CCD schools sit in a single county. NULL for "
                "RESAs, state agencies, state-special pseudo-districts, "
                "multi-county charters, and districts no NCES file lists. "
                "Both rules apply to the district's directory_year. "
                f"{_directory_source_note()}"
            ),
            examples=["13285"],
        ),
        *_directory_address_properties(
            entity="district office", with_phone_website=False
        ),
        _property(
            "active",
            "boolean",
            role="attribute",
            required=False,
            join_projected=False,
            description=(
                "True when the district appears in the latest CCD LEA "
                f"directory snapshot ({ccd_year}) with an open operational "
                "status (Open/New/Added/Changed agency/Reopened); False "
                "otherwise (an LEA the snapshot lists as Closed or Future, "
                "and closed/historical district codes absent from it). "
                "Exception: for state-operated entity "
                "types the CCD LEA universe structurally excludes "
                "(district_type state_school / state_special), absence is not "
                "evidence of closure, so absent rows are NULL -- e.g. the "
                "operating Georgia Schools for the Deaf/Blind, where False "
                "would misread as 'closed'."
            ),
            examples=[True],
        ),
        _directory_year_property("district"),
    ]

    # Schema-object summary of the cross-dataset link key so MCP consumers find
    # it without scanning per-property customProperties.
    schema_custom_props = [
        {
            "property": "link_keys",
            "value": [
                {
                    "column": "district_census_id",
                    "target": "census.school_district",
                    "via": "crosswalks.ga_census_crosswalk",
                    "note": (
                        "5-digit Census school-district code (NOT a county "
                        "FIPS). To link to county-level Census data, join "
                        "through the crosswalk school_district -> county FIPS "
                        "(a district is not 1:1 with a county). NULL for RESAs, "
                        "state agencies, state-special pseudo-districts, and "
                        "unmapped charters/state schools."
                    ),
                }
            ],
        }
    ]

    # Standard (Census-matchable) districts must always resolve a Census ID.
    # Charters/state schools/RESAs/state agencies legitimately may be NULL.
    extra_quality = [
        {
            "name": "standard_districts_have_census_id",
            "description": (
                "Every standard (Census-matchable) district has a non-null "
                "district_census_id."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE district_type = 'standard' "
                "AND district_census_id IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "standard_districts_have_county",
            "description": (
                "Every standard district active in the CCD snapshot carries "
                "a county_fips."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE district_type = 'standard' "
                "AND active AND county_fips IS NULL"
            ),
            "mustBe": 0,
        },
        *_directory_quality(table="district"),
    ]

    return build_dimension_contract(
        dim_id="education._dimensions.districts",
        name="districts",
        scope="domain",
        domain="education",
        physical_basename="districts",
        description={
            "purpose": (
                "Education districts dimension. One row per GOSA district code "
                "with its latest name, district type, the 5-digit Census "
                "school-district code used for cross-dataset linking, and "
                "directory attributes (county, office address, coordinates, "
                "active flag, directory_year) from the NCES CCD."
            ),
            "usage": (
                "Join from any education fact table's district_code FK on "
                "district_code to attach district_name / district_type, and use "
                "district_census_id to link to Census school-district data "
                "(and, via the crosswalk, to county-level Census datasets -- a "
                "district is not 1:1 with a county)."
            ),
            "limitations": (
                "Latest name only (no slowly-changing history). Charter names "
                "the source cut at a fixed width are completed from a longer "
                "GOSA spelling of the same district; a few with no full "
                "spelling on record remain cut. "
                "district_census_id is the Census school-district code (NOT a "
                "county FIPS); it is NULL for RESAs, state agencies, and "
                "state-special pseudo-districts, and for any charter/state "
                "school lacking a host-county mapping. Charters and state "
                "schools are otherwise mapped to their host county's primary "
                "Census school district. Directory attributes (county_fips, "
                "address, coordinates) come from the NCES CCD LEA directory, "
                f"{ccd_year}, with office coordinates and county from the "
                f"NCES EDGE LEA geocodes, {edge_year} (an LEA new since that "
                "EDGE year has NULL coordinates and county); a district the "
                "snapshot does not list as operating carries its last-known "
                "attributes from an earlier NCES year (directory_year), so "
                "they can be years old. NCES LEA files before SY 2006-07 "
                "carry no coordinates. active reflects the snapshot only. "
                "nces_district_id is intentionally not stored: for Georgia it "
                "is just '13' + district_census_id, so it is derivable from "
                "what is already stored."
            ),
        },
        tags=["education", "dimension", "districts"],
        s3_location=(f"s3://{S3_GOLD_BUCKET}/education/_dimensions/districts.parquet"),
        local_path=f"{LOCAL_GOLD_ROOT}/education/_dimensions/districts.parquet",
        schema_description=(
            "Districts dimension table; single (non-partitioned) Parquet file."
        ),
        granularity="One row per district_code.",
        properties=properties,
        schema_custom_props=schema_custom_props,
        extra_quality=extra_quality,
        version="1.2.0",
    )


def build_schools_contract() -> dict:
    """Build the education schools dimension contract."""
    # Enum vocabularies live in the build script (same live-constants pattern
    # as district_type) so contract and build logic can never drift.
    from src.etl.education.build_dimensions import (
        GRADE_SPAN_VALUES,
        LOCALE_ENUM,
        SCHOOL_LEVEL_ENUM,
    )

    ccd_year, edge_year = _directory_years()
    properties = [
        _property(
            "district_code",
            "string",
            role="key",
            required=True,
            pk_position=1,
            description=(
                "GOSA district code (zero-padded). Composite primary key part 1 "
                "and FK to the districts dimension."
            ),
            examples=["601"],
            relationships=[{"to": "districts.district_code"}],
        ),
        _property(
            "school_code",
            "string",
            role="key",
            required=True,
            pk_position=2,
            description=(
                "4-digit GOSA school code (zero-padded). Composite primary key "
                "part 2. NOT globally unique on its own."
            ),
            examples=["0103"],
        ),
        _property(
            "school_name",
            "string",
            role="attribute",
            required=False,
            description="School name in title case (latest name; no history).",
            examples=["Centennial High School"],
        ),
        _property(
            "former_names",
            "string",
            role="attribute",
            required=False,
            join_projected=False,
            description=(
                "Earlier names published under this school's code, joined with "
                "'; ', most recent first: the name a GaDOE registry rename "
                "replaced (SCHOOL_NAME_OVERRIDES in build_dimensions.py), then "
                "every other name the source files gave the code in any year, "
                "except the current name written another way (case, "
                "punctuation, a cut, an abbreviation), a 2014-2015 Georgia "
                "Insights 15-character short name, a placeholder, and a name "
                "another open school in the same district has now. Usually a "
                "rename; sometimes the school the code belonged to before GaDOE "
                "reused it, whose earlier-year figures are under this code. "
                "NULL when there is none. Name lookups (MCP resolve_entity, "
                "Data Talk) match each name. Not joined into fact output."
            ),
            examples=["Royston Elementary School"],
        ),
        _property(
            "school_level",
            "string",
            role="attribute",
            required=False,
            join_projected=False,
            enum=SCHOOL_LEVEL_ENUM,
            description=(
                "School level, from the CCD's own school-level classification "
                "mapped as: Elementary -> elementary, Middle -> middle, High -> "
                "high; any CCD level is overridden to k12 when the grade span "
                "covers at least grade 3 down (incl. pk/k) through grade 11 "
                "up; every other CCD level (Other, Prekindergarten, Ungraded, "
                "Adult Education, Secondary; the numeric codes of files before "
                "SY 2017-18: 1 Primary, 2 Middle, 3 High, 4 Other) -> other; "
                "NULL when the CCD reports the level as not reported or not "
                "applicable in the school's directory_year, or no NCES file "
                f"lists the school. {_directory_source_note()} Declared as an "
                "enum, so it is also a fact-query filter on every topic that "
                "joins this dimension (filters to school-level rows)."
            ),
            examples=["high"],
        ),
        _property(
            "grade_low",
            "string",
            role="attribute",
            required=False,
            join_projected=False,
            description=(
                "Lowest grade offered, in the repo's canonical grade codes: "
                "pk, k, 01-12 (strings because of pk/k; matches the "
                "grade_level vocabulary used by fact tables)."
            ),
            examples=["pk"],
        ),
        _property(
            "grade_high",
            "string",
            role="attribute",
            required=False,
            join_projected=False,
            description=(
                "Highest grade offered, in the repo's canonical grade codes: "
                "pk, k, 01-12."
            ),
            examples=["05"],
        ),
        _property(
            "county_fips",
            "string",
            role="attribute",
            required=False,
            join_projected=False,
            description=(
                "5-digit county FIPS of the school's location county "
                "(validated against the global counties dimension). "
                f"{_directory_source_note()}"
            ),
            examples=["13285"],
        ),
        _property(
            "nces_school_id",
            "string",
            role="attribute",
            required=False,
            join_projected=False,
            description=(
                "12-digit NCES school id (CCD ncessch) -- the federal link "
                "key for joining to NCES/EDGE datasets."
            ),
            examples=["130000100593"],
        ),
        *_directory_address_properties(entity="school", with_phone_website=True),
        _property(
            "locale",
            "string",
            role="attribute",
            required=False,
            join_projected=False,
            enum=LOCALE_ENUM,
            description=(
                "NCES urban-centric locale, collapsed to its major class: "
                "codes 11-13 -> city, 21-23 -> suburb, 31-33 -> town, "
                "41-43 -> rural. NULL when unassigned, when the school's "
                "directory_year is before 2007 (SY 2006-07 introduced the "
                "urban-centric scheme), or no NCES file lists the school. "
                "Declared as an enum, so it is also a "
                "fact-query filter on every topic that joins this dimension "
                "(filters to school-level rows)."
            ),
            examples=["rural"],
        ),
        _property(
            "charter",
            "boolean",
            role="attribute",
            required=False,
            join_projected=False,
            description=(
                "CCD charter-school flag. NULL when no NCES file lists the "
                "school. Boolean by design -- not a fact-query filter."
            ),
            examples=[False],
        ),
        _property(
            "active",
            "boolean",
            role="attribute",
            required=False,
            join_projected=False,
            description=(
                "True when the school appears in the latest CCD directory "
                f"snapshot ({ccd_year}) with an open operational status "
                "(Open/New/Added/Changed agency/Reopened); False otherwise "
                "(a school the snapshot lists as Closed or Future, and "
                "closed/historical school codes absent from it). Directory "
                "attributes do not follow active: an inactive school carries "
                "its last-known attributes (directory_year). Exception: for "
                "schools "
                "absent from the snapshot under state-operated district types "
                "the CCD universe structurally excludes (state_school / "
                "state_special), absence is structural, so active is NULL."
            ),
            examples=[True],
        ),
        _directory_year_property("school"),
    ]

    schema_custom_props = [
        {
            "property": "composite_key_note",
            "value": (
                "school_code is NOT globally unique -- the same 4-digit code "
                "(e.g. 0101) recurs across districts. The primary key is the "
                "(district_code, school_code) pair."
            ),
        }
    ]

    grade_quoted = ", ".join(f"'{g}'" for g in GRADE_SPAN_VALUES)
    extra_quality = [
        {
            "name": "school_code_is_4_char",
            "description": "school_code is a 4-character zero-padded code.",
            "dimension": "conformity",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE school_code IS NOT NULL "
                "AND LENGTH(school_code) != 4"
            ),
            "mustBe": 0,
        },
        {
            "name": "grade_span_in_vocabulary",
            "description": (
                "grade_low / grade_high use the canonical grade codes "
                "(pk, k, 01-12). Not a contract enum on purpose -- an enum "
                "would auto-become a fact-query filter, and the grade span "
                "is not meant to be one."
            ),
            "dimension": "conformity",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE "
                f"(grade_low IS NOT NULL AND grade_low NOT IN ({grade_quoted})) "
                f"OR (grade_high IS NOT NULL AND grade_high NOT IN ({grade_quoted}))"
            ),
            "mustBe": 0,
        },
        {
            "name": "directory_attributes_have_a_year",
            "description": (
                "A school with an NCES id has the directory_year its "
                "attributes come from, and one without has none."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE "
                "(nces_school_id IS NULL) != (directory_year IS NULL)"
            ),
            "mustBe": 0,
        },
        *_directory_quality(table="school"),
    ]

    return build_dimension_contract(
        dim_id="education._dimensions.schools",
        name="schools",
        scope="domain",
        domain="education",
        physical_basename="schools",
        description={
            "purpose": (
                "Education schools dimension. One row per "
                "(district_code, school_code) pair with the school's latest "
                "name and directory attributes (school level, grade span, "
                "county, address, phone, website, coordinates, locale, "
                "charter/active flags, directory_year) from the NCES CCD."
            ),
            "usage": (
                "Join from an education fact table on BOTH district_code AND "
                "school_code (the composite key) to attach school_name. Joining "
                "on school_code alone is incorrect -- school codes are not "
                "globally unique. The school_level and locale enums are also "
                "fact-query filters on every school-grain topic."
            ),
            "limitations": (
                "Latest name only (no slowly-changing history). Names the "
                "source cut at a fixed width are completed from a longer "
                "GOSA or NCES spelling of the same school; a few with no full "
                "spelling on record remain cut. school_code is "
                "not globally unique; always join on the composite key. "
                "Directory attributes come from the NCES CCD school "
                f"directory, {ccd_year} (website reported for roughly 4 in 10 "
                "Georgia schools), with coordinates, county and locale from "
                f"the NCES EDGE school geocodes, {edge_year}: a school new "
                "since that EDGE year has NULL coordinates, county and "
                "locale. A school the snapshot does not list as operating "
                "carries its last-known attributes from an earlier NCES year "
                "(directory_year, SY 2003-04 on), so they can be years old: "
                "files before SY 2015-16 publish no website and files before "
                "SY 2006-07 no urban-centric locale, and older addresses are "
                "in capitals. Schools no NCES file lists (mostly ones that "
                "closed before SY 2003-04 or whose GOSA code NCES never "
                "carried) keep NULL attributes. active reflects the snapshot "
                "only."
            ),
        },
        tags=["education", "dimension", "schools"],
        s3_location=(f"s3://{S3_GOLD_BUCKET}/education/_dimensions/schools.parquet"),
        local_path=f"{LOCAL_GOLD_ROOT}/education/_dimensions/schools.parquet",
        schema_description=(
            "Schools dimension table; single (non-partitioned) Parquet file. "
            "Composite primary key (district_code, school_code)."
        ),
        granularity="One row per (district_code, school_code) pair.",
        properties=properties,
        schema_custom_props=schema_custom_props,
        extra_quality=extra_quality,
        version="1.2.0",
    )


def build_demographics_contract() -> dict:
    """Build the global demographics dimension contract."""
    from src.utils.demographics import DEMOGRAPHIC_CATEGORIES

    categories = sorted(set(DEMOGRAPHIC_CATEGORIES.values()))

    properties = [
        _property(
            "demographic",
            "string",
            role="key",
            required=True,
            pk_position=1,
            description=(
                "Canonical demographic code (snake_case). Primary key; natural "
                "join key for every fact table's demographic FK."
            ),
            examples=["black"],
        ),
        _property(
            "demographic_label",
            "string",
            role="attribute",
            required=False,
            description="Human-readable demographic label.",
            examples=["Black"],
        ),
        _property(
            "demographic_category",
            "string",
            role="attribute",
            required=False,
            enum=categories,
            description=(
                "Category the demographic belongs to (e.g. race, gender, "
                "economic, special_population, grade, aggregate)."
            ),
            examples=["race"],
        ),
    ]

    schema_custom_props = [
        {
            "property": "semantics",
            "value": {
                "mutual_exclusivity": (
                    "Not guaranteed: groups overlap across categories and may "
                    "be nested within one (active_duty is a subset of "
                    "military_connected in some datasets). Read the topic's "
                    "definitions and non_additive declarations. Counts reconcile "
                    "only for complete, disjoint, available groups; rates "
                    "generally do not add."
                ),
                "denominator": (
                    "When published, 'all' is the total within the other selected "
                    "filters. Never add it to its subgroups. Subgroup rates use "
                    "their own group's denominator."
                ),
                "combined_buckets": (
                    "Never combine asian_pacific_islander with its split "
                    "asian/pacific_islander components for the same population "
                    "and period. A topic may change convention between years; "
                    "its enum can therefore contain both conventions."
                ),
                "code_source": (
                    "This dimension is data-driven and carries no enum of "
                    "demographic codes; the canonical code list is the UNION of "
                    "the per-topic fact-table demographic enums, which remain "
                    "the source of truth for validating a fact's demographic "
                    "values."
                ),
            },
        }
    ]

    return build_dimension_contract(
        dim_id="_dimensions.demographics",
        name="demographics",
        scope="global",
        domain="shared",
        physical_basename="demographics",
        description={
            "purpose": (
                "Global demographics dimension shared across all domains. One "
                "row per canonical demographic code with its label and "
                "category."
            ),
            "usage": (
                "Join from any fact table's demographic FK on demographic to "
                "attach demographic_label / demographic_category."
            ),
            "limitations": (
                "Demographic groups may overlap across or within categories. "
                "Read each topic's definitions and non_additive declarations; "
                "use its published 'all' total when available. See the schema "
                "'semantics' custom property for the full rules."
            ),
        },
        tags=["shared", "dimension", "demographics"],
        s3_location=f"s3://{S3_GOLD_BUCKET}/_dimensions/demographics.parquet",
        local_path=f"{LOCAL_GOLD_ROOT}/_dimensions/demographics.parquet",
        schema_description=(
            "Demographics dimension table; single (non-partitioned) Parquet "
            "file. Shared globally across domains."
        ),
        granularity="One row per demographic code.",
        properties=properties,
        schema_custom_props=schema_custom_props,
    )


def build_counties_contract() -> dict:
    """Build the global counties dimension contract."""
    properties = [
        _property(
            "county_fips",
            "string",
            role="key",
            required=True,
            pk_position=1,
            description=(
                "5-digit county FIPS code (state prefix 13 + 3-digit county). "
                "Primary key; natural join key for every fact table's "
                "county_fips FK."
            ),
            examples=["13121"],
        ),
        _property(
            "county_name",
            "string",
            role="attribute",
            required=True,
            description="County name in title case, without 'County' suffix.",
            examples=["Fulton"],
        ),
    ]

    extra_quality = [
        {
            "name": "county_fips_is_5_digit_ga",
            "description": (
                "county_fips is a 5-digit code with Georgia state prefix 13."
            ),
            "dimension": "conformity",
            "query": (
                "SELECT COUNT(*) FROM {object} "
                "WHERE county_fips IS NOT NULL "
                "AND NOT regexp_matches(county_fips, '^13[0-9]{3}$')"
            ),
            "mustBe": 0,
        },
        {
            "name": "all_159_counties_present",
            "description": "Georgia has exactly 159 counties.",
            "dimension": "completeness",
            "query": "SELECT COUNT(*) FROM {object}",
            "mustBe": 159,
        },
    ]

    return build_dimension_contract(
        dim_id="_dimensions.counties",
        name="counties",
        scope="global",
        domain="shared",
        physical_basename="counties",
        description={
            "purpose": (
                "Global Georgia counties dimension shared across all domains. "
                "One row per county with its 5-digit FIPS code and name."
            ),
            "usage": (
                "Join from any fact table's county_fips FK on county_fips to "
                "attach county_name."
            ),
            "limitations": (
                "Counties only (159 rows); consolidated city-county "
                "governments appear under the county name (e.g. "
                "Athens-Clarke under Clarke). Name-to-FIPS resolution for "
                "source data happens upstream via "
                "src/utils/crosswalks.add_county_fips."
            ),
        },
        tags=["shared", "dimension", "counties", "geography"],
        s3_location=f"s3://{S3_GOLD_BUCKET}/_dimensions/counties.parquet",
        local_path=f"{LOCAL_GOLD_ROOT}/_dimensions/counties.parquet",
        schema_description=(
            "Counties dimension table; single (non-partitioned) Parquet file. "
            "Shared globally across domains."
        ),
        granularity="One row per Georgia county.",
        properties=properties,
        extra_quality=extra_quality,
    )


def districts_contract_path() -> Path:
    """Return the git-tracked path for the districts dimension contract."""
    return CONTRACTS_DIR / "education" / "_dimensions" / "districts.odcs.yaml"


def schools_contract_path() -> Path:
    """Return the git-tracked path for the schools dimension contract."""
    return CONTRACTS_DIR / "education" / "_dimensions" / "schools.odcs.yaml"


def demographics_contract_path() -> Path:
    """Return the git-tracked path for the demographics dimension contract."""
    return CONTRACTS_DIR / "_dimensions" / "demographics.odcs.yaml"


def emit_districts_contract() -> Path:
    """Build + write the districts dimension contract; return its path."""
    return write_dimension_contract(
        districts_contract_path(), build_districts_contract()
    )


def emit_schools_contract() -> Path:
    """Build + write the schools dimension contract; return its path."""
    return write_dimension_contract(schools_contract_path(), build_schools_contract())


def emit_demographics_contract() -> Path:
    """Build + write the demographics dimension contract; return its path."""
    return write_dimension_contract(
        demographics_contract_path(), build_demographics_contract()
    )


def counties_contract_path() -> Path:
    """Return the git-tracked path for the counties dimension contract."""
    return CONTRACTS_DIR / "_dimensions" / "counties.odcs.yaml"


def emit_counties_contract() -> Path:
    """Build + write the counties dimension contract; return its path."""
    return write_dimension_contract(counties_contract_path(), build_counties_contract())


def build_tracts_contract() -> dict:
    """Build the global tracts dimension contract (2020-vintage GA tracts).

    Only ``tract_name`` is join-projected into fact-query output. The other
    attributes set ``join_projected: false`` deliberately: ``county_name``
    would collide with the counties dim's projection on any topic joining
    both (the registry collision guard skips such topics), the fact tables
    carry their own ``county_fips`` column, and the decennial
    ``population_2020`` sitting next to ACS estimates in fact output would
    invite mixing two different population measures. All four stay served
    by the dimension endpoints.
    """
    properties = [
        _property(
            "tract_geoid",
            "string",
            role="key",
            required=True,
            pk_position=1,
            description=(
                "11-digit census tract GEOID (2-digit state 13 + 3-digit "
                "county + 6-digit tract), 2020 boundary vintage. Primary "
                "key; natural join key for every fact table's tract_geoid "
                "FK. ACS 5-year vintages 2020+ use these boundaries."
            ),
            examples=["13121011100"],
        ),
        _property(
            "tract_name",
            "string",
            role="attribute",
            required=True,
            description=(
                "Census tract display name as published (e.g. 'Census "
                "Tract 111'). Tract numbers are only unique within a "
                "county — pair with the county for an unambiguous label."
            ),
            examples=["Census Tract 111"],
        ),
        _property(
            "county_fips",
            "string",
            role="attribute",
            required=True,
            description=(
                "5-digit FIPS of the county containing the tract (tracts "
                "never cross county lines). Equals the first 5 digits of "
                "tract_geoid."
            ),
            examples=["13121"],
            relationships=[{"to": "counties.county_fips"}],
            join_projected=False,
        ),
        _property(
            "county_name",
            "string",
            role="attribute",
            required=True,
            description=(
                "Containing county's name (title case, no 'County' "
                "suffix), denormalized from the counties dimension for "
                "human-readable tract labels."
            ),
            examples=["Fulton"],
            join_projected=False,
        ),
        _property(
            "land_area_sq_mi",
            "float64",
            role="attribute",
            required=True,
            description=(
                "Land area in square miles (2020 Gazetteer ALAND_SQMI). "
                "Zero for the small number of entirely-water tracts."
            ),
            examples=[2.297],
            join_projected=False,
        ),
        _property(
            "population_2020",
            "int64",
            role="attribute",
            required=True,
            description=(
                "Total population from the 2020 Decennial Census "
                "(P.L. 94-171 P1_001N) — a April 1, 2020 full count, NOT "
                "an ACS estimate. Convenience column for weighting and "
                "context; do not mix with ACS population_count metrics."
            ),
            examples=[4145],
            join_projected=False,
        ),
    ]

    extra_quality = [
        {
            "name": "tract_geoid_is_11_digit_ga",
            "description": (
                "tract_geoid is an 11-digit code with Georgia state prefix 13."
            ),
            "dimension": "conformity",
            "query": (
                "SELECT COUNT(*) FROM {object} "
                "WHERE tract_geoid IS NOT NULL "
                "AND NOT regexp_matches(tract_geoid, '^13[0-9]{9}$')"
            ),
            "mustBe": 0,
        },
        {
            "name": "all_2796_tracts_present",
            "description": "Georgia has exactly 2,796 tracts (2020 vintage).",
            "dimension": "completeness",
            "query": "SELECT COUNT(*) FROM {object}",
            "mustBe": 2796,
        },
        {
            "name": "county_fips_matches_geoid_prefix",
            "description": ("county_fips equals the first 5 digits of tract_geoid."),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} "
                "WHERE county_fips IS DISTINCT FROM substr(tract_geoid, 1, 5)"
            ),
            "mustBe": 0,
        },
        {
            "name": "land_area_non_negative",
            "description": "land_area_sq_mi is never negative.",
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} "
                "WHERE land_area_sq_mi IS NOT NULL AND land_area_sq_mi < 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "population_2020_sums_to_ga_total",
            "description": (
                "Tract populations sum to Georgia's 2020 Census total "
                "(10,711,908) — a whole-file completeness checksum."
            ),
            "dimension": "completeness",
            "query": "SELECT COALESCE(SUM(population_2020), 0) FROM {object}",
            "mustBe": 10711908,
        },
    ]

    return build_dimension_contract(
        dim_id="_dimensions.tracts",
        name="tracts",
        scope="global",
        domain="shared",
        physical_basename="tracts",
        description={
            "purpose": (
                "Global Georgia census tracts dimension (2020 boundary "
                "vintage, 2,796 tracts) shared across all domains. One row "
                "per tract with its 11-digit GEOID, display name, "
                "containing county, land area, and 2020 Census population."
            ),
            "usage": (
                "Join from any fact table's tract_geoid FK on tract_geoid "
                "to attach tract_name. County context comes from "
                "county_fips / county_name (tracts never cross county "
                "lines)."
            ),
            "limitations": (
                "2020-vintage boundaries only — matches ACS 5-year "
                "vintages 2020 onward; pre-2020 ACS vintages used 2010 "
                "tracts and would need boundary harmonization (not "
                "provided). Tract numbers repeat across counties; only "
                "tract_geoid is unique. population_2020 is the decennial "
                "full count (April 1, 2020), not an ACS estimate."
            ),
        },
        tags=["shared", "dimension", "tracts", "geography", "census"],
        s3_location=f"s3://{S3_GOLD_BUCKET}/_dimensions/tracts.parquet",
        local_path=f"{LOCAL_GOLD_ROOT}/_dimensions/tracts.parquet",
        schema_description=(
            "Census tracts dimension table; single (non-partitioned) "
            "Parquet file. Shared globally across domains."
        ),
        granularity="One row per Georgia census tract (2020 vintage).",
        properties=properties,
        extra_quality=extra_quality,
    )


def tracts_contract_path() -> Path:
    """Return the git-tracked path for the tracts dimension contract."""
    return CONTRACTS_DIR / "_dimensions" / "tracts.odcs.yaml"


def emit_tracts_contract() -> Path:
    """Build + write the tracts dimension contract; return its path."""
    return write_dimension_contract(tracts_contract_path(), build_tracts_contract())


GA_BLOCK_GROUP_COUNT = 7446


def build_block_groups_contract() -> dict:
    """Build the global block groups dimension contract (2020-vintage GA).

    Only ``block_group_name`` is join-projected into fact-query output: the
    containing ``tract_geoid`` / ``county_fips`` would collide with fact
    columns or other dimensions' projections (the registry collision guard
    skips such topics), and the decennial counts next to ACS estimates would
    invite mixing measures. All stay served by the dimension endpoints.
    """
    properties = [
        _property(
            "block_group_geoid",
            "string",
            role="key",
            required=True,
            pk_position=1,
            description=(
                "12-digit census block group GEOID (2-digit state 13 + "
                "3-digit county + 6-digit tract + 1-digit block group), 2020 "
                "boundary vintage. Primary key; natural join key for every "
                "fact table's block_group_geoid FK. ACS 5-year vintages 2020+ "
                "use these boundaries."
            ),
            examples=["131210111001"],
        ),
        _property(
            "block_group_name",
            "string",
            role="attribute",
            required=True,
            description=(
                "Self-contained display name: block group, tract and county "
                "as published by the Census (e.g. 'Block Group 2, Census "
                "Tract 9501, Appling County'). Block group numbers repeat "
                "across tracts; only block_group_geoid is unique."
            ),
            examples=["Block Group 2, Census Tract 9501, Appling County"],
        ),
        _property(
            "tract_geoid",
            "string",
            role="attribute",
            required=True,
            description=(
                "11-digit GEOID of the containing 2020 census tract (block "
                "groups nest in tracts): the first 11 digits of "
                "block_group_geoid."
            ),
            examples=["13121011100"],
            relationships=[{"to": "tracts.tract_geoid"}],
            join_projected=False,
        ),
        _property(
            "county_fips",
            "string",
            role="attribute",
            required=True,
            description=(
                "5-digit FIPS of the containing county: the first 5 digits "
                "of block_group_geoid."
            ),
            examples=["13121"],
            relationships=[{"to": "counties.county_fips"}],
            join_projected=False,
        ),
        _property(
            "land_area_sq_mi",
            "float64",
            role="attribute",
            required=True,
            description=(
                "Land area in square miles: the 2020 TIGER/Line ALAND20 of "
                "the block group's blocks, summed. Zero for water-only block "
                "groups."
            ),
            examples=[0.412],
            join_projected=False,
        ),
        _property(
            "population_2020",
            "int64",
            role="attribute",
            required=True,
            description=(
                "Total population from the 2020 Decennial Census (P.L. "
                "94-171 P1_001N), an April 1, 2020 count, NOT an ACS "
                "estimate."
            ),
            examples=[1532],
            join_projected=False,
        ),
        _property(
            "housing_units_2020",
            "int64",
            role="attribute",
            required=True,
            description="Housing units, 2020 Decennial Census (P.L. 94-171 H1_001N).",
            examples=[640],
            join_projected=False,
        ),
        _property(
            "households_2020",
            "int64",
            role="attribute",
            required=True,
            description=(
                "Occupied housing units (households), 2020 Decennial Census "
                "(P.L. 94-171 H1_002N)."
            ),
            examples=[598],
            join_projected=False,
        ),
    ]

    extra_quality = [
        {
            "name": "block_group_geoid_is_12_digit_ga",
            "description": (
                "block_group_geoid is a 12-digit code with Georgia state prefix 13."
            ),
            "dimension": "conformity",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE block_group_geoid IS NOT NULL "
                "AND NOT regexp_matches(block_group_geoid, '^13[0-9]{10}$')"
            ),
            "mustBe": 0,
        },
        {
            "name": f"all_{GA_BLOCK_GROUP_COUNT}_block_groups_present",
            "description": "Georgia has exactly 7,446 block groups (2020 vintage).",
            "dimension": "completeness",
            "query": "SELECT COUNT(*) FROM {object}",
            "mustBe": GA_BLOCK_GROUP_COUNT,
        },
        {
            "name": "geography_prefixes_match_geoid",
            "description": (
                "tract_geoid is the first 11 and county_fips the first 5 "
                "digits of block_group_geoid."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS DISTINCT "
                "FROM substr(block_group_geoid, 1, 11) OR county_fips IS "
                "DISTINCT FROM substr(block_group_geoid, 1, 5)"
            ),
            "mustBe": 0,
        },
        {
            "name": "households_within_housing_units",
            "description": (
                "Counts are non-negative, households never exceed housing "
                "units, and land area is never negative."
            ),
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE households_2020 < 0 OR "
                "population_2020 < 0 OR households_2020 > housing_units_2020 "
                "OR land_area_sq_mi < 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "population_2020_sums_to_ga_total",
            "description": (
                "Block group populations sum to Georgia's 2020 Census total "
                "(10,711,908)."
            ),
            "dimension": "completeness",
            "query": "SELECT COALESCE(SUM(population_2020), 0) FROM {object}",
            "mustBe": 10711908,
        },
        {
            "name": "housing_units_2020_sums_to_ga_total",
            "description": (
                "Block group housing units sum to Georgia's 2020 Census total "
                "(4,410,956)."
            ),
            "dimension": "completeness",
            "query": "SELECT COALESCE(SUM(housing_units_2020), 0) FROM {object}",
            "mustBe": 4410956,
        },
        {
            "name": "households_2020_sums_to_ga_total",
            "description": (
                "Block group households (occupied housing units) sum to "
                "Georgia's 2020 Census total (4,020,808)."
            ),
            "dimension": "completeness",
            "query": "SELECT COALESCE(SUM(households_2020), 0) FROM {object}",
            "mustBe": 4020808,
        },
    ]

    return build_dimension_contract(
        dim_id="_dimensions.block_groups",
        name="block_groups",
        scope="global",
        domain="shared",
        physical_basename="block_groups",
        description={
            "purpose": (
                "Global Georgia census block groups dimension (2020 boundary "
                "vintage, 7,446 block groups) shared across all domains. One "
                "row per block group with its 12-digit GEOID, display name, "
                "containing tract and county, land area, and 2020 Census "
                "population, housing units and households."
            ),
            "usage": (
                "Join from any fact table's block_group_geoid FK on "
                "block_group_geoid to attach block_group_name. Tract and "
                "county context come from tract_geoid / county_fips (block "
                "groups nest in tracts, tracts in counties)."
            ),
            "limitations": (
                "2020-vintage boundaries only, matching ACS 5-year vintages "
                "2020 onward. Block group numbers repeat across tracts; only "
                "block_group_geoid is unique. The 2020 counts are decennial "
                "full counts (April 1, 2020) with the Census's "
                "disclosure-avoidance noise, not ACS estimates."
            ),
        },
        tags=["shared", "dimension", "block_groups", "geography", "census"],
        s3_location=f"s3://{S3_GOLD_BUCKET}/_dimensions/block_groups.parquet",
        local_path=f"{LOCAL_GOLD_ROOT}/_dimensions/block_groups.parquet",
        schema_description=(
            "Census block groups dimension table; single (non-partitioned) "
            "Parquet file. Shared globally across domains."
        ),
        granularity="One row per Georgia census block group (2020 vintage).",
        properties=properties,
        extra_quality=extra_quality,
    )


def block_groups_contract_path() -> Path:
    """Return the git-tracked path for the block groups dimension contract."""
    return CONTRACTS_DIR / "_dimensions" / "block_groups.odcs.yaml"


def emit_block_groups_contract() -> Path:
    """Build + write the block groups dimension contract; return its path."""
    return write_dimension_contract(
        block_groups_contract_path(), build_block_groups_contract()
    )


# --------------------------------------------------------------------------- #
# Places (Georgia incorporated cities and towns) and the place-county bridge.
# Built by src/etl/build_places_dimension.py from the PEP city and town files
# and the 2025 Census Gazetteer.
# --------------------------------------------------------------------------- #

# place_type vocabulary (the Census legal description, collapsed).
PLACE_TYPES: tuple[str, ...] = ("city", "town", "consolidated_government")


def build_places_contract() -> dict:
    """Build the global places dimension contract.

    Only ``place_name`` is join-projected into fact-query output: the county
    codes would collide with a fact table's own ``county_fips`` (the registry
    collision guard skips such topics), and the rest are directory attributes
    served by the dimension endpoints. ``place_type`` is enum-bearing, so it
    stays a fact-query filter on every topic that joins the dimension.
    """
    properties = [
        _property(
            "place_fips",
            "string",
            role="key",
            required=True,
            pk_position=1,
            description=(
                "7-digit Census place code: state 13 + the 5-digit FIPS place "
                "code. Primary key; natural join key for every fact table's "
                "place_fips FK."
            ),
            examples=["1304000"],
        ),
        _property(
            "place_name",
            "string",
            role="attribute",
            required=True,
            description=(
                "Place name without the Census legal suffix ('Atlanta', 'Lake "
                "Park'); consolidated governments keep their full name "
                "('Athens-Clarke County unified government', 'Macon-Bibb "
                "County'). The latest name the Census Bureau published for the "
                "code."
            ),
            examples=["Atlanta"],
        ),
        _property(
            "place_type",
            "string",
            role="attribute",
            required=True,
            enum=list(PLACE_TYPES),
            description=(
                "'city' or 'town' (the Census legal description), or "
                "'consolidated_government' for a consolidated or unified "
                "city-county government and Macon-Bibb County. Columbus is "
                "consolidated with Muscogee County but the Census calls it a "
                "city; consolidated_county_fips marks every consolidation."
            ),
            examples=["city"],
            join_projected=False,
        ),
        _property(
            "county_fips",
            "string",
            role="attribute",
            required=True,
            description=(
                "5-digit FIPS of the county holding the largest share of the "
                "place's people (its primary county). Places in more than one "
                "county have every county in the place_counties lookup table."
            ),
            examples=["13121"],
            relationships=[{"to": "counties.county_fips"}],
            join_projected=False,
        ),
        _property(
            "consolidated_county_fips",
            "string",
            role="attribute",
            required=False,
            description=(
                "For the eight consolidated city-county governments (Athens-"
                "Clarke, Augusta-Richmond, Columbus, Cusseta-Chattahoochee, "
                "Echols County, Georgetown-Quitman, Macon-Bibb, Webster "
                "County), the county the government covers; NULL for every "
                "other place. Athens-Clarke and Augusta-Richmond are the "
                "'balance' of the consolidated government: they exclude the "
                "towns inside the county that kept their own charters "
                "(Winterville and part of Bogart; Hephzibah and part of "
                "Blythe), so "
                "the city is slightly smaller than the county."
            ),
            examples=["13059"],
            relationships=[{"to": "counties.county_fips"}],
            join_projected=False,
        ),
        _property(
            "active",
            "boolean",
            role="attribute",
            required=True,
            description=(
                "True when the place is in the latest Census estimates "
                "(Vintage 2025). False for a place that dissolved or merged; "
                "successor_place_fips names the place that took over its area "
                "where there is one."
            ),
            examples=[True],
            join_projected=False,
        ),
        _property(
            "first_year",
            "int32",
            role="attribute",
            required=True,
            description=(
                "First July 1 year the resident_population topic has an "
                "estimate for the place. A city that incorporated after 2000 "
                "can start before its incorporation: each Census series "
                "estimates every year on the boundaries in force at its end."
            ),
            examples=[2000],
            join_projected=False,
        ),
        _property(
            "last_year",
            "int32",
            role="attribute",
            required=True,
            description=(
                "Last July 1 year the resident_population topic has an estimate for "
                "the place."
            ),
            examples=[2025],
            join_projected=False,
        ),
        _property(
            "successor_place_fips",
            "string",
            role="attribute",
            required=False,
            description=(
                "For a dissolved or merged place, the place that took over its "
                "area (Macon city and Payne city -> Macon-Bibb County; Helena "
                "and McRae -> McRae-Helena). NULL otherwise."
            ),
            examples=["1349008"],
            join_projected=False,
        ),
        _property(
            "land_area_sq_mi",
            "float64",
            role="attribute",
            required=False,
            description=(
                "Land area in square miles, 2025 Census Gazetteer (January 1, "
                "2025 boundaries). NULL for places no longer active."
            ),
            examples=[134.36],
            join_projected=False,
        ),
        _property(
            "latitude",
            "float64",
            role="attribute",
            required=False,
            description=(
                "Internal point latitude (WGS84), 2025 Census Gazetteer. NULL for "
                "places no longer active."
            ),
            examples=[33.7628],
            join_projected=False,
        ),
        _property(
            "longitude",
            "float64",
            role="attribute",
            required=False,
            description=(
                "Internal point longitude (WGS84), 2025 Census Gazetteer. NULL for "
                "places no longer active."
            ),
            examples=[-84.4227],
            join_projected=False,
        ),
    ]

    extra_quality = [
        {
            "name": "place_fips_is_7_digit_ga",
            "description": "place_fips is a 7-digit code with Georgia state prefix 13.",
            "dimension": "conformity",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE place_fips IS NOT NULL "
                "AND NOT regexp_matches(place_fips, '^13[0-9]{5}$')"
            ),
            "mustBe": 0,
        },
        {
            "name": "first_year_not_after_last_year",
            "description": (
                "first_year <= last_year, within the estimate years 2000-2025."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE first_year > last_year "
                "OR first_year < 2000 OR last_year > 2025"
            ),
            "mustBe": 0,
        },
        {
            "name": "active_places_run_to_2025",
            "description": (
                "An active place has estimates through 2025; an inactive one "
                "ends earlier and has no Gazetteer attributes."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE (active AND (last_year <> 2025 "
                "OR land_area_sq_mi IS NULL)) OR (NOT active AND (last_year = 2025 "
                "OR land_area_sq_mi IS NOT NULL))"
            ),
            "mustBe": 0,
        },
        {
            "name": "successor_only_on_inactive_places",
            "description": "successor_place_fips is set only on inactive places.",
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE successor_place_fips IS NOT NULL "
                "AND active"
            ),
            "mustBe": 0,
        },
    ]

    return build_dimension_contract(
        dim_id="_dimensions.places",
        name="places",
        scope="global",
        domain="shared",
        physical_basename="places",
        description={
            "purpose": (
                "Global Georgia places dimension: every incorporated city and "
                "town (and consolidated city-county government) the Census "
                "Bureau's Population Estimates Program has estimated since "
                "2000, one row per 7-digit place code, with its name, type, "
                "primary county, years covered, and land area and location."
            ),
            "usage": (
                "Join from any fact table's place_fips FK on place_fips to "
                "attach place_name. Every county a place lies in is in the "
                "place_counties lookup table."
            ),
            "limitations": (
                "Incorporated places only: unincorporated communities (census "
                "designated places such as Evans or Martinez) are not "
                "included. A place's code can change when its government does "
                "(Macon city became Macon-Bibb County in 2014); each code is "
                "its own row, linked by successor_place_fips. Names and land "
                "areas are the latest published; city boundaries change with "
                "annexations."
            ),
        },
        tags=["shared", "dimension", "places", "geography", "census"],
        s3_location=f"s3://{S3_GOLD_BUCKET}/_dimensions/places.parquet",
        local_path=f"{LOCAL_GOLD_ROOT}/_dimensions/places.parquet",
        schema_description=(
            "Places (cities and towns) dimension table; single "
            "(non-partitioned) Parquet file. Shared globally across domains."
        ),
        granularity=(
            "One row per Georgia incorporated place (city, town or consolidated "
            "government)."
        ),
        properties=properties,
        extra_quality=extra_quality,
    )


def places_contract_path() -> Path:
    """Return the git-tracked path for the places dimension contract."""
    return CONTRACTS_DIR / "_dimensions" / "places.odcs.yaml"


def emit_places_contract() -> Path:
    """Build + write the places dimension contract; return its path."""
    return write_dimension_contract(places_contract_path(), build_places_contract())


def build_place_counties_contract() -> dict:
    """Build the place-county bridge lookup table contract.

    A lookup table, not an FK target: no fact table joins it. It answers which
    counties a city or town lies in and how its people split between them.
    """
    properties = [
        _property(
            "place_fips",
            "string",
            role="key",
            required=True,
            pk_position=1,
            description="7-digit Census place code (places.place_fips).",
            examples=["1304000"],
            relationships=[{"to": "places.place_fips"}],
        ),
        _property(
            "county_fips",
            "string",
            role="key",
            required=True,
            pk_position=2,
            description="5-digit FIPS of a county the place lies in.",
            examples=["13121"],
            relationships=[{"to": "counties.county_fips"}],
        ),
        _property(
            "is_primary_county",
            "boolean",
            role="attribute",
            required=True,
            description=(
                "True for the county holding the largest share of the place's "
                "people (places.county_fips); exactly one per place."
            ),
            examples=[True],
        ),
        _property(
            "population_share",
            "float64",
            role="attribute",
            required=True,
            description=(
                "Share of the place's July 1 population living in this county "
                "(0-1), in share_year. Shares add up to 1 per place. Can be 0 "
                "for a sliver of a city with no residents in a second county."
            ),
            examples=[0.91],
        ),
        _property(
            "share_year",
            "int32",
            role="attribute",
            required=True,
            description=(
                "The July 1 year population_share describes: 2025 for active "
                "places, the place's last estimate year otherwise."
            ),
            examples=[2025],
        ),
    ]

    extra_quality = [
        {
            "name": "shares_add_up_to_one",
            "description": (
                "Each place's county shares add up to 1, with exactly one primary "
                "county."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT place_fips, SUM(population_share) AS s,"
                " SUM(CASE WHEN is_primary_county THEN 1 ELSE 0 END) AS p"
                " FROM {object} GROUP BY place_fips)"
                " WHERE ABS(s - 1) > 1e-9 OR p <> 1"
            ),
            "mustBe": 0,
        },
        {
            "name": "population_share_in_range",
            "description": "population_share is between 0 and 1.",
            "dimension": "accuracy",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE population_share < 0 OR "
                "population_share > 1"
            ),
            "mustBe": 0,
        },
    ]

    return build_dimension_contract(
        dim_id="_dimensions.place_counties",
        name="place_counties",
        scope="global",
        domain="shared",
        physical_basename="place_counties",
        description={
            "purpose": (
                "Which Georgia counties each city and town lies in: one row "
                "per place and county, with the share of the place's people "
                "in that county (from the Census Bureau's population "
                "estimates for each part)."
            ),
            "usage": (
                "Look up a place's counties by place_fips, or a county's "
                "cities and towns by county_fips. Not joined to fact tables."
            ),
            "limitations": (
                "Shares are for one July 1 year (share_year) and move with "
                "annexations. Incorporated places only."
            ),
        },
        tags=["shared", "dimension", "places", "counties", "geography", "census"],
        s3_location=f"s3://{S3_GOLD_BUCKET}/_dimensions/place_counties.parquet",
        local_path=f"{LOCAL_GOLD_ROOT}/_dimensions/place_counties.parquet",
        schema_description=(
            "Place-county bridge lookup table; single (non-partitioned) "
            "Parquet file. Shared globally across domains."
        ),
        granularity="One row per Georgia incorporated place and county it lies in.",
        properties=properties,
        extra_quality=extra_quality,
    )


def place_counties_contract_path() -> Path:
    """Return the git-tracked path for the place-county bridge contract."""
    return CONTRACTS_DIR / "_dimensions" / "place_counties.odcs.yaml"


def emit_place_counties_contract() -> Path:
    """Build + write the place-county bridge contract; return its path."""
    return write_dimension_contract(
        place_counties_contract_path(), build_place_counties_contract()
    )

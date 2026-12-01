"""Shared reader, maps and prose for the CDC atlas window topics (A3).

CDC's Division for Heart Disease and Stroke Prevention publishes, for its
Interactive Atlas of Heart Disease and Stroke, one data.cdc.gov (Socrata)
dataset per condition and 3-year window: "Heart Disease Mortality Data Among
US Adults (35+) by State/Territory and County - {window}" and the matching
"Stroke Mortality Data ..." datasets, 2015-2017 through 2022-2024
(data.cdc.gov has no 2020-2022 dataset: CDC posted that window only as an
ArcGIS Living Atlas layer, :data:`ARCGIS_ONLY_WINDOWS`, which is not read;
the undated ``48mw-5apu`` / ``kgsi-35re`` are 2014-2016). The downloader
(``src/etl/health/cdc_atlas/download.py``) keeps Georgia's rows of each, plus
its Socrata metadata JSON, in one bronze directory per topic. Two gold topics
read them the same way through this module:

- ``health/cdc_atlas/heart_disease_mortality`` (``heart_disease_*`` files)
- ``health/cdc_atlas/stroke_mortality`` (``stroke_*`` files)

Keep the interface stable (both transforms import it); extend it only
additively (new functions, or new keyword arguments with defaults).

Source shape (each topic's ``bronze-data-structure.md``): one row per
location (Georgia ``13`` and its 159 counties) x sex (``Overall``, ``Male``,
``Female``) x race/ethnicity, fully crossed, every column a string.
``data_value`` is the age-standardized death rate per 100,000 adults 35 and
older over the window (spatially smoothed on county rows), empty where CDC
withholds it, and then ``data_value_footnote_symbol`` / ``data_value_footnote``
are ``~`` / ``Insufficient Data``. ``year`` is the window's CENTER year.
The race groups change between releases: the 2015-2017 to 2018-2020 windows
carry CDC's four bridged-race groups (Asian and Pacific Islander combined),
the 2019-2021 window on the six single-race groups (Asian, Native Hawaiian or
Other Pacific Islander and More than one race separate).

Interface:

- Specs: :class:`Window` (``start``, ``end``, ``dataset_id``; ``.center`` =
  CDC's ``year``, ``.year`` = the gold ``year`` (the END year), ``.label``
  ``"2022-2024"``), :class:`AtlasTopic`, :data:`TOPICS` (topic name -> spec,
  with the window pins: each dataset id -> its 3-year window, cross-checked
  against the downloader's tables at import) and :func:`topic_spec`.
- Maps: :data:`SEX_MAP` (``Overall``/``Male``/``Female`` -> ``all``/``male``/
  ``female``), :data:`RACE_LABELS` (per race era, bronze label -> the
  ``DEMOGRAPHIC_ALIASES`` label it stands for), :data:`RACE_MAPS` (per era,
  bronze label -> ``demographic`` key), :data:`RACE_MAP` (both eras),
  :data:`DEMOGRAPHIC_ORDER`, :data:`ERA_DEMOGRAPHICS`, the era names
  :data:`BRIDGED_RACE` / :data:`SINGLE_RACE` and the pinned
  :data:`FIRST_SINGLE_RACE_YEAR` (2021, the 2019-2021 window).
- Reading: :func:`bronze_files` (the pinned file set exactly: a missing or
  extra file stops the run), :func:`read_window` (one window: header, Georgia
  filter, constants, metadata title/description/ICD codes, center year,
  geography, race era, suppression pattern, strict numeric parse; records the
  file, read loss, bronze rows and a ``windows`` note on the manifest),
  :func:`read_topic` (every window plus the FIPS/name check against the
  counties dimension).
- Gold: :data:`KEY_METRIC` (``age_adjusted_death_rate_per_100k``),
  :data:`METRIC_COLUMNS`, :data:`CATEGORICALS`, :data:`STANDARD_COLUMNS`,
  :data:`TARGET_TYPES`, :data:`NATURAL_KEYS`, :data:`DEDUP_KEYS`, and
  :func:`to_gold` (categoricals mapped and recorded, keys built, collision
  guard, dedup, geography nulling, sorted).
- Facts for prose (all read from gold or bronze, never typed in):
  :func:`county_coverage` (counties with a published both-sexes rate per
  race group, min/max over the years), :func:`state_rate` (Georgia's
  published rate for one cell), :func:`sparse_groups` (where the groups
  published for at most :data:`FEW_COUNTIES` counties are published),
  :func:`county_where_state_withheld`, :func:`window_metadata` (each
  window's data source and Socrata dates) and :func:`county_names`.
- Documented extremes (§4b, preserved): :func:`check_documented_extremes`
  stops the run when gold's zero cells or highest rate leave the topic's
  pins (each topic keeps its own) and returns the facts the prose uses;
  :func:`extremes_quality_check` keeps the zero pin on gold;
  :func:`add_manifest_notes` records them.
- Contract pieces: :func:`column_declarations`, :func:`shared_quality_checks`,
  :func:`year_meaning`, :func:`year_description`, :data:`NULL_MEANING`
  (with :func:`reliability_rules_text`, CDC's rules), :func:`limitations`
  (composes the sentences below and stops the run unless Data Talk's cut is
  exactly :func:`limitations_lead`), the sentence builders
  :func:`method_text` (:func:`method_sentence`, :func:`release_notes`,
  :func:`covid_sentence`), :func:`race_sentence`,
  :func:`inference_sentence`, :func:`multiracial_text`,
  :func:`suppression_sentence`, :func:`withheld_state_text`,
  :func:`extremes_sentence`, :func:`pooling_sentence`,
  :func:`oasis_sentence`, :func:`trends_sentence`, and :func:`usage_text`,
  :func:`source_text`, :data:`SOURCE_URL`.

Usage::

    from src.etl.health.cdc_atlas import _atlas

    spec = _atlas.topic_spec("stroke_mortality")
    raw = _atlas.read_topic(spec, manifest)
    gold = _atlas.to_gold(raw, manifest)
    extremes = _atlas.check_documented_extremes(
        spec, gold, zero_cells=ZERO_RATE_CELLS, zero_text=ZERO_RATE_TEXT,
        highest=HIGHEST_RATE,
    )
"""

from __future__ import annotations

import json
import logging
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from functools import cache
from pathlib import Path

import polars as pl

from src.datatalk.answerer import _truncate_at_sentence
from src.etl.health.cdc_atlas.download import (
    ATLAS_PAGE,
    HEART_TITLE,
    HEART_WINDOWS,
    STROKE_TITLE,
    STROKE_WINDOWS,
)
from src.utils.demographics import CANONICAL_DEMOGRAPHICS, DEMOGRAPHIC_ALIASES
from src.utils.readers import read_bronze_file
from src.utils.transformers import (
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    harmonize_columns,
    null_aggregate_geography,
)
from src.utils.validators import HEALTH_DOMAIN_CONFIG

logger = logging.getLogger(__name__)

__all__ = [
    "ARCGIS_ONLY_WINDOWS",
    "AtlasTopic",
    "BRIDGED_RACE",
    "CATEGORICALS",
    "DEDUP_KEYS",
    "DEMOGRAPHIC_ORDER",
    "ERA_DEMOGRAPHICS",
    "FEW_COUNTIES",
    "FIRST_SINGLE_RACE_YEAR",
    "KEY_METRIC",
    "LOW_RATE",
    "METRIC_COLUMNS",
    "NATURAL_KEYS",
    "NULL_MEANING",
    "PANDEMIC_YEARS",
    "RACE_LABELS",
    "RACE_MAP",
    "RACE_MAPS",
    "SEX_MAP",
    "SINGLE_RACE",
    "SOURCE_URL",
    "STANDARD_COLUMNS",
    "TARGET_TYPES",
    "TOPICS",
    "Window",
    "YEAR_WINDOW",
    "add_manifest_notes",
    "bronze_files",
    "check_documented_extremes",
    "column_declarations",
    "county_coverage",
    "county_names",
    "county_where_state_withheld",
    "covid_sentence",
    "extremes_quality_check",
    "extremes_sentence",
    "inference_sentence",
    "limitations",
    "limitations_lead",
    "method_sentence",
    "method_text",
    "multiracial_text",
    "oasis_sentence",
    "pooling_sentence",
    "race_sentence",
    "read_topic",
    "read_window",
    "release_notes",
    "reliability_rules_text",
    "shared_quality_checks",
    "source_text",
    "sparse_groups",
    "state_rate",
    "suppression_sentence",
    "to_gold",
    "topic_spec",
    "trends_sentence",
    "usage_text",
    "window_metadata",
    "withheld_state_text",
    "year_description",
    "year_meaning",
]

# =============================================================================
# Source constants
# =============================================================================

BRONZE_ROOT = Path("data/bronze/health/cdc_atlas")
COUNTIES_DIM = Path("data/gold/_dimensions/counties.parquet")
SOURCE_URL = ATLAS_PAGE
STATE_FIPS = "13"
STATE_NAME = "Georgia"
STATE_ABBR = "GA"
NUM_GEORGIA_COUNTIES = 159
FIRST_HEALTH_YEAR = 2000  # domain floor (src/etl/health/CLAUDE.md, Year semantics)

# The 20 columns every window file serves, in order. Two views add one
# Socrata point column at the end (geocoded_column / georeference: a
# centroid, never read); anything else stops the run.
SOURCE_COLUMNS = [
    "year",
    "locationabbr",
    "locationdesc",
    "geographiclevel",
    "datasource",
    "class",
    "topic",
    "data_value",
    "data_value_unit",
    "data_value_type",
    "data_value_footnote_symbol",
    "data_value_footnote",
    "stratificationcategory1",
    "stratification1",
    "stratificationcategory2",
    "stratification2",
    "topicid",
    "locationid",
    "y_lat",
    "x_lon",
]
OPTIONAL_POINT_COLUMNS = {"geocoded_column", "georeference"}

# Columns constant in every file (the condition's own two are on the spec).
CONSTANTS = {
    "datasource": "NVSS",
    "class": "Cardiovascular Diseases",
    "data_value_unit": "per 100,000 population",
    "stratificationcategory1": "Sex",
    "stratificationcategory2": "Race/Ethnicity",
}
LEVEL_STATE, LEVEL_COUNTY = "State", "County"
# data_value_type by geographic level: county rates are smoothed, the state's
# are not (pinned; a change of method label stops the run).
VALUE_TYPES = {
    LEVEL_STATE: "Age-adjusted, 3-year Average Rate",
    LEVEL_COUNTY: "Age-adjusted, Spatially Smoothed, 3-year Average Rate",
}
DETAIL_LEVELS = {LEVEL_STATE: "state", LEVEL_COUNTY: "county"}
SUPPRESSED_SYMBOL = "~"
SUPPRESSED_TEXT = "Insufficient Data"
# Every dataset's description opens with this sentence (window filled in).
DESCRIPTION_LEAD = (
    "{start} to {end}, 3-year average. Rates are age-standardized. County "
    "rates are spatially smoothed."
)
METHOD_KEY = "Glossary/Methodology"
RATE_DECIMALS = 1
FLOAT_NOISE = 1e-9
# Every description names its data source in one sentence before the atlas
# pointer ("Data source: National Vital Statistics System. Additional data,
# maps, ..."); read by window_metadata for the release notes.
DATA_SOURCE_RE = re.compile(r"Data source: (.+?)\.\s+Additional")

#: CDC's ArcGIS Living Atlas layers for windows data.cdc.gov has no dataset
#: for (owner ``data_cdc``, in the Living Atlas search group; checked
#: 2026-10-28 by an arcgis.com item search and the data.cdc.gov catalog).
#: Not read: named in ``year_meaning`` only.
ARCGIS_ONLY_WINDOWS: dict[str, dict[str, str]] = {
    "heart_disease_mortality": {"2020-2022": "870b8cfb42eb40fc9544d6c5bcca7f8e"},
    "stroke_mortality": {"2020-2022": "e1a428474df841b49822b4fe59a47ef0"},
}
#: The COVID-19 pandemic's main death years (U.S. excess deaths 2020-2022).
PANDEMIC_YEARS = (2020, 2022)
#: Rates above 0 and below this are counted in the extremes prose.
LOW_RATE = 5.0
#: A race group published for at most this many counties in every year is
#: described place by place (``sparse_groups``), not by its county count.
FEW_COUNTIES = 2
#: Rows updated on data.cdc.gov more than this long after the dataset was
#: created are reported as updated after first posting (release notes).
REPOST_GAP_DAYS = 180
#: The contract ``year_window``: every rate pools 3 years, named by the
#: window's end year. The emitter reads ``overlapping`` (True: consecutive
#: windows share two years) from the gold years; MCP and Data Talk then never
#: trend the windows as an annual series (``src/mcp/planning``).
YEAR_WINDOW: dict[str, int] = {"years": 3}
# The ACS wording rule (src/mcp/planning.overlapping_period_years): an
# "N-year" phrase together with the word for shared years in the `year`
# description. The year_window declaration decides first, so the wording no
# longer matters to Data Talk; year_description still refuses the pairing,
# so the topic never reads as a survey estimate should the declaration go.
_N_YEAR = re.compile(r"\b\d+[- ]year\b", re.IGNORECASE)
_OVERLAP = re.compile(r"\boverlap", re.IGNORECASE)

# =============================================================================
# Topic specs and window pins
# =============================================================================


@dataclass(frozen=True, order=True)
class Window:
    """One CDC 3-year window dataset."""

    start: int
    end: int
    dataset_id: str

    @property
    def center(self) -> int:
        """CDC's ``year`` value: the window's center year."""
        return self.start + 1

    @property
    def year(self) -> int:
        """The gold ``year``: the window's END year (platform convention)."""
        return self.end

    @property
    def label(self) -> str:
        """``"2022-2024"``."""
        return f"{self.start}-{self.end}"


@dataclass(frozen=True)
class AtlasTopic:
    """What differs between the two atlas topics."""

    topic: str  # gold topic name
    file_prefix: str  # bronze file names: {prefix}_{start}_{end}_{id}.csv
    condition: str  # prose: "heart disease" / "stroke"
    source_topic: str  # bronze `topic` value
    topic_id: str  # bronze `topicid` value
    icd10: str  # ICD-10 codes the metadata names
    title_template: str  # Socrata dataset title, "{w}" = "2015-2017"
    windows: tuple[Window, ...]

    @property
    def bronze_dir(self) -> Path:
        return BRONZE_ROOT / self.topic

    @property
    def years(self) -> list[int]:
        return [w.year for w in self.windows]

    @property
    def condition_title(self) -> str:
        return self.condition[0].upper() + self.condition[1:]

    def window_for_year(self, year: int) -> Window:
        return next(w for w in self.windows if w.year == year)


# Window pins: dataset id -> its 3-year window (checked against each
# dataset's title and description every run). A new window is a new dataset
# id: add it here and to the downloader, re-run /bronze-data-structure, then
# revisit the dated prose of both topics.
WINDOW_PINS: dict[str, dict[str, tuple[int, int]]] = {
    "heart_disease_mortality": {
        "mfvi-hkb9": (2015, 2017),
        "6x7h-usvx": (2016, 2018),
        "s6p7-fvbw": (2017, 2019),
        "jiwm-ppbh": (2018, 2020),
        "55yu-xksw": (2019, 2021),
        "th8y-thx5": (2021, 2023),
        "mri7-5jtw": (2022, 2024),
    },
    "stroke_mortality": {
        "v246-z5tb": (2015, 2017),
        "tqwu-4a7k": (2016, 2018),
        "ua33-yiiu": (2017, 2019),
        "g5fg-bgtw": (2018, 2020),
        "vutr-sfkh": (2019, 2021),
        "cpdh-8cna": (2021, 2023),
        "y5ii-knwc": (2022, 2024),
    },
}
_DOWNLOADER_WINDOWS = {
    "heart_disease_mortality": HEART_WINDOWS,
    "stroke_mortality": STROKE_WINDOWS,
}
for _topic, _pins in WINDOW_PINS.items():
    _served = {
        dataset: tuple(int(y) for y in window.split("-"))
        for window, dataset in _DOWNLOADER_WINDOWS[_topic].items()
    }
    if _served != _pins:
        raise RuntimeError(f"{_topic}: window pins disagree with download.py")
    if any(end - start != 2 for start, end in _pins.values()):
        raise RuntimeError(f"{_topic}: a pinned window is not 3 years")


def _windows(topic: str) -> tuple[Window, ...]:
    return tuple(
        sorted(Window(s, e, dataset) for dataset, (s, e) in WINDOW_PINS[topic].items())
    )


TOPICS: dict[str, AtlasTopic] = {
    "heart_disease_mortality": AtlasTopic(
        topic="heart_disease_mortality",
        file_prefix="heart_disease",
        condition="heart disease",
        source_topic="Heart Disease Mortality",
        topic_id="T2",
        icd10="I00-I09, I11, I13, I20-I51",
        title_template=HEART_TITLE,
        windows=_windows("heart_disease_mortality"),
    ),
    "stroke_mortality": AtlasTopic(
        topic="stroke_mortality",
        file_prefix="stroke",
        condition="stroke",
        source_topic="Stroke Mortality",
        topic_id="T6",
        icd10="I60-I69",
        title_template=STROKE_TITLE,
        windows=_windows("stroke_mortality"),
    ),
}


def topic_spec(topic: str) -> AtlasTopic:
    """One atlas topic's spec: ``heart_disease_mortality`` / ``stroke_mortality``."""
    return TOPICS[topic]


# =============================================================================
# Categorical maps
# =============================================================================

#: ``stratification1`` -> ``sex`` (``all`` = both sexes, the total).
SEX_MAP: dict[str, str] = {"Overall": "all", "Male": "male", "Female": "female"}

BRIDGED_RACE = "bridged_race"
SINGLE_RACE = "single_race"
#: First gold year (window END year) on the single-race groups: the 2019-2021
#: window. Pinned: a re-pull that moves the change stops the run.
FIRST_SINGLE_RACE_YEAR = 2021

#: Per race era, ``stratification2`` label -> the ``DEMOGRAPHIC_ALIASES``
#: label it stands for (the source's own labels are not all aliases).
#: CDC's atlas shows White, Black, AIAN and Asian/Pacific Islander groups as
#: non-Hispanic and Hispanic as any race (the trends dataset's description;
#: CDC's 2022-2024 atlas maps label "White (Non-Hispanic)"), so the groups are
#: mutually exclusive (§5a). The bridged era's "Asian and Pacific Islander"
#: is the combined bucket (§5b), never ``asian``; the single-race era splits
#: Asian from Native Hawaiian or Other Pacific Islander.
RACE_LABELS: dict[str, dict[str, str]] = {
    BRIDGED_RACE: {
        "Overall": "ALL",
        "White": "WHITE",
        "Black": "BLACK",
        "Hispanic": "HISPANIC",
        "American Indian and Alaskan Native": "AMERICAN INDIAN/ALASKA NATIVE",
        "Asian and Pacific Islander": "ASIAN/PACIFIC ISLANDER",
    },
    SINGLE_RACE: {
        "Overall": "ALL",
        "White": "WHITE",
        "Black": "BLACK",
        "Hispanic": "HISPANIC",
        "American Indian or Alaska Native": "AMERICAN INDIAN OR ALASKA NATIVE",
        "Asian": "ASIAN",
        "Native Hawaiian or Other Pacific Islander": (
            "NATIVE HAWAIIAN OR OTHER PACIFIC ISLANDER"
        ),
        "More than one race": "TWO OR MORE RACES",
    },
}
#: Per era, bronze label -> ``demographic`` key, through DEMOGRAPHIC_ALIASES.
RACE_MAPS: dict[str, dict[str, str]] = {
    era: {label: DEMOGRAPHIC_ALIASES[alias] for label, alias in labels.items()}
    for era, labels in RACE_LABELS.items()
}
_EXPECTED_KEYS = {
    BRIDGED_RACE: {
        "all",
        "white",
        "black",
        "hispanic",
        "native_american",
        "asian_pacific_islander",
    },
    SINGLE_RACE: {
        "all",
        "white",
        "black",
        "hispanic",
        "native_american",
        "asian",
        "pacific_islander",
        "multiracial",
    },
}
for _era, _map in RACE_MAPS.items():
    if set(_map.values()) != _EXPECTED_KEYS[_era] or not (
        set(_map.values()) <= CANONICAL_DEMOGRAPHICS
    ):
        raise RuntimeError(f"{_era}: race map gives {sorted(_map.values())}")
#: Both eras (shared labels map to the same key in each).
RACE_MAP: dict[str, str] = {**RACE_MAPS[BRIDGED_RACE], **RACE_MAPS[SINGLE_RACE]}
#: The demographic keys each era publishes.
ERA_DEMOGRAPHICS: dict[str, list[str]] = {
    era: sorted(keys) for era, keys in _EXPECTED_KEYS.items()
}
#: Display order of the demographic enum (``all`` first).
DEMOGRAPHIC_ORDER = [
    "all",
    "white",
    "black",
    "hispanic",
    "asian",
    "pacific_islander",
    "asian_pacific_islander",
    "native_american",
    "multiracial",
]


def era_of_year(year: int) -> str:
    """The race era of a gold year (window end year)."""
    return SINGLE_RACE if year >= FIRST_SINGLE_RACE_YEAR else BRIDGED_RACE


# =============================================================================
# Gold schema (shared by both topics)
# =============================================================================

KEY_METRIC = "age_adjusted_death_rate_per_100k"
METRIC_COLUMNS = [KEY_METRIC]
CATEGORICALS = ["demographic", "sex"]
STANDARD_COLUMNS = [
    "year",
    "county_fips",
    "tract_geoid",
    *CATEGORICALS,
    *METRIC_COLUMNS,
    "detail_level",
]
TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "county_fips": pl.Utf8,
    "tract_geoid": pl.Utf8,
    "demographic": pl.Utf8,
    "sex": pl.Utf8,
    KEY_METRIC: pl.Float64,
    "detail_level": pl.Utf8,
}
NATURAL_KEYS = ["year", "county_fips", "tract_geoid", *CATEGORICALS]
DEDUP_KEYS = {
    "county": ["year", "county_fips", *CATEGORICALS],
    "state": ["year", *CATEGORICALS],
}

# =============================================================================
# Bronze file set
# =============================================================================


def _file_names(spec: AtlasTopic, w: Window) -> tuple[str, str]:
    stem = f"{spec.file_prefix}_{w.start}_{w.end}"
    return f"{stem}_{w.dataset_id}.csv", f"{stem}_metadata_{w.dataset_id}.json"


def bronze_files(spec: AtlasTopic) -> list[tuple[Window, Path, Path]]:
    """``(window, csv, metadata json)`` for every pinned window, oldest first.

    The directory must hold exactly the pinned files (plus the provenance and
    structure docs): a missing or an extra CSV/JSON stops the run, so a new
    CDC window is never read before it is pinned and analyzed.
    """
    expected = {n for w in spec.windows for n in _file_names(spec, w)}
    found = {p.name for p in spec.bronze_dir.glob("*") if p.suffix in {".csv", ".json"}}
    missing, extra = sorted(expected - found), sorted(found - expected)
    if missing or extra:
        raise ValueError(f"{spec.bronze_dir}: missing {missing}, extra {extra}")
    return [
        (w, *(spec.bronze_dir / n for n in _file_names(spec, w))) for w in spec.windows
    ]


# =============================================================================
# Reading one window
# =============================================================================


def _fail_on(df: pl.DataFrame, condition: pl.Expr, what: str, cols: list[str]) -> None:
    bad = df.filter(condition.fill_null(True))
    if bad.height:
        raise ValueError(f"{bad.height} rows {what}: {bad.select(cols).head(5).rows()}")


def _check_metadata(spec: AtlasTopic, w: Window, meta_path: Path) -> dict:
    """Title, description lead and ICD-10 codes as pinned; returns a note."""
    meta = json.loads(meta_path.read_bytes())
    title = spec.title_template.format(w=w.label)
    lead = DESCRIPTION_LEAD.format(start=w.start, end=w.end)
    custom = meta.get("metadata", {}).get("custom_fields", {})
    info = {k.strip(): v for k, v in custom.get("Dataset Information", {}).items()}
    icd = str(info.get(METHOD_KEY, "")).strip()
    problems = [
        (what, got, want)
        for what, got, want in [
            ("id", meta.get("id"), w.dataset_id),
            ("title", meta.get("name"), title),
            ("description lead", (meta.get("description") or "")[: len(lead)], lead),
            ("ICD-10 codes", icd, f"ICD 10 codes: {spec.icd10}"),
        ]
        if got != want
    ]
    if problems:
        raise ValueError(f"{meta_path.name}: metadata off its pins: {problems}")
    issued = custom.get("Common Core", {}).get("Issued")
    updated = meta.get("rowsUpdatedAt")
    return {
        "dataset_id": w.dataset_id,
        "window": w.label,
        "gold_year": w.year,
        "cdc_center_year": w.center,
        "issued": issued,
        "rows_updated": (
            datetime.fromtimestamp(updated, UTC).date().isoformat() if updated else None
        ),
    }


def _check_shape(spec: AtlasTopic, w: Window, df: pl.DataFrame, name: str) -> None:
    """Constants, center year, geography codes, level labels (hard failures)."""
    for col, want in {
        **CONSTANTS,
        "topic": spec.source_topic,
        "topicid": spec.topic_id,
        "year": str(w.center),
    }.items():
        got = df[col].unique().to_list()
        if got != [want]:
            raise ValueError(f"{name}: {col} is {got}, expected [{want!r}]")
    is_state = pl.col("geographiclevel") == LEVEL_STATE
    _fail_on(
        df,
        ~pl.col("geographiclevel").is_in(list(VALUE_TYPES)),
        "with an unknown geographiclevel",
        ["geographiclevel"],
    )
    _fail_on(
        df,
        pl.col("data_value_type")
        != pl.col("geographiclevel").replace_strict(VALUE_TYPES),
        "with a data_value_type off its level's pin",
        ["geographiclevel", "data_value_type"],
    )
    _fail_on(
        df,
        pl.when(is_state)
        .then(
            (pl.col("locationid") != STATE_FIPS)
            | (pl.col("locationdesc") != STATE_NAME)
        )
        .otherwise(~pl.col("locationid").str.contains(rf"^{STATE_FIPS}\d{{3}}$")),
        "with a location code off its level",
        ["geographiclevel", "locationid", "locationdesc"],
    )


def _race_era(df: pl.DataFrame, w: Window, name: str) -> str:
    """The race era from the file's own labels, checked against the pin."""
    labels = set(df["stratification2"].unique().to_list())
    eras = [era for era, m in RACE_MAPS.items() if labels == set(m)]
    if len(eras) != 1:
        raise ValueError(f"{name}: race labels {sorted(labels)} match no era")
    if eras[0] != era_of_year(w.year):
        raise ValueError(
            f"{name}: {eras[0]} labels, but the pin puts {w.label} in "
            f"{era_of_year(w.year)} (first single-race year {FIRST_SINGLE_RACE_YEAR})"
        )
    sexes = set(df["stratification1"].unique().to_list())
    if sexes != set(SEX_MAP):
        raise ValueError(f"{name}: sex labels {sorted(sexes)}")
    return eras[0]


def _parse_rate(df: pl.DataFrame, name: str) -> pl.DataFrame:
    """``data_value`` -> Float64; suppression exactly where the footnote says.

    A value is empty exactly where the footnote is ``~`` / ``Insufficient
    Data``; any other footnote, a value beside a footnote, or a non-numeric
    value stops the run. Rates are published to 0.1.
    """
    suppressed = pl.col("data_value_footnote_symbol").is_not_null()
    _fail_on(
        df,
        suppressed
        & (
            (pl.col("data_value_footnote_symbol") != SUPPRESSED_SYMBOL)
            | (pl.col("data_value_footnote") != SUPPRESSED_TEXT)
        ),
        "with an unknown footnote",
        ["data_value_footnote_symbol", "data_value_footnote"],
    )
    _fail_on(
        df,
        suppressed.ne(pl.col("data_value").is_null())
        | (pl.col("data_value_footnote").is_null() != ~suppressed),
        "where the value and the suppression footnote disagree",
        ["locationid", "data_value", "data_value_footnote_symbol"],
    )
    parsed = df.with_columns(
        pl.col("data_value").cast(pl.Float64, strict=True).alias("rate"),
        suppressed.alias("suppressed"),
    )
    v = pl.col("rate") * 10**RATE_DECIMALS
    _fail_on(
        parsed,
        pl.col("rate").is_not_null() & ((v - v.round()).abs() > FLOAT_NOISE),
        f"with a rate not rounded to {RATE_DECIMALS} decimal",
        ["locationid", "data_value"],
    )
    return parsed


def read_window(
    spec: AtlasTopic,
    w: Window,
    csv_path: Path,
    meta_path: Path,
    manifest: TransformManifest,
) -> pl.DataFrame:
    """One window file -> its checked, typed rows (Georgia + 159 counties).

    Returns one row per location x sex x race label with ``file``,
    ``dataset_id``, ``window``, ``year`` (the gold year: the window's END
    year), ``era``, ``detail_level`` (``state``/``county``), ``fips``,
    ``area_name``, ``sex_label``, ``race_label``, ``rate`` (Float64, NULL
    where suppressed) and ``suppressed``. Records the file, its read loss and
    its bronze rows under the gold year; the metadata facts go into the
    returned frame's caller via :func:`read_topic`'s ``windows`` note.
    """
    name = csv_path.name
    df, loss = read_bronze_file(csv_path, infer_schema_length=0, return_loss=True)
    manifest.record_read_loss(w.year, name, loss["raw_rows"], loss["parsed_rows"])
    manifest.record_bronze(w.year, df.height)
    bronze_columns = list(df.columns)
    # Header: the 20 source columns in order, plus at most one Socrata point
    # column (a centroid, dropped) -- a renamed column stops here (§4.1).
    extra = df.columns[len(SOURCE_COLUMNS) :]
    if df.columns[: len(SOURCE_COLUMNS)] != SOURCE_COLUMNS or not (
        set(extra) <= OPTIONAL_POINT_COLUMNS and len(extra) <= 1
    ):
        raise ValueError(f"{name}: header {df.columns}")
    # Georgia filter: the download asked Socrata for Georgia rows only, so
    # this drops nothing; recorded so a national re-pull would show it.
    outside = df.filter(pl.col("locationabbr") != STATE_ABBR)
    if outside.height:
        manifest.record_filtered(w.year, outside.height, "not_georgia")
        logger.info(
            f"{name}: dropped {outside.height} rows outside Georgia, e.g. "
            f"{outside['locationabbr'].unique().head(3).to_list()}"
        )
    df = df.filter(pl.col("locationabbr") == STATE_ABBR)
    _check_shape(spec, w, df, name)
    # Era by the file's own race labels (checked against the pinned year).
    era = _race_era(df, w, name)
    manifest.record_file(csv_path, w.year, era, df.height, bronze_columns)
    n_races = len(RACE_MAPS[era])
    expected_rows = (NUM_GEORGIA_COUNTIES + 1) * len(SEX_MAP) * n_races
    keys = ["locationid", "stratification1", "stratification2"]
    if df.height != expected_rows or df.select(keys).is_duplicated().any():
        raise ValueError(
            f"{name}: {df.height} rows (expected {expected_rows} unique "
            "location x sex x race rows)"
        )
    parsed = _parse_rate(df, name)
    return parsed.select(
        pl.lit(name).alias("file"),
        pl.lit(w.dataset_id).alias("dataset_id"),
        pl.lit(w.label).alias("window"),
        pl.lit(w.year, dtype=pl.Int32).alias("year"),
        pl.lit(era).alias("era"),
        pl.col("geographiclevel").replace_strict(DETAIL_LEVELS).alias("detail_level"),
        pl.col("locationid").alias("fips"),
        pl.col("locationdesc").alias("area_name"),
        pl.col("stratification1").alias("sex_label"),
        pl.col("stratification2").alias("race_label"),
        "rate",
        "suppressed",
    )


def _check_geography(raw: pl.DataFrame) -> None:
    """Georgia + the dimension's 159 counties in every window, names matching."""
    dim = pl.read_parquet(COUNTIES_DIM)
    if dim.height != NUM_GEORGIA_COUNTIES:
        raise ValueError(f"Counties dimension has {dim.height} rows")
    want = sorted([STATE_FIPS, *dim["county_fips"].to_list()])
    per_window = raw.group_by("window").agg(pl.col("fips").unique().sort())
    off = per_window.filter(pl.col("fips") != pl.lit(want, dtype=pl.List(pl.Utf8)))
    if off.height:
        raise ValueError(f"Windows without Georgia + 159 counties: {off['window']}")
    names = (
        raw.select("fips", "area_name")
        .unique()
        .join(
            dim.select(
                pl.col("county_fips").alias("fips"),
                (pl.col("county_name") + " County").alias("dim_name"),
            ).vstack(pl.DataFrame({"fips": [STATE_FIPS], "dim_name": [STATE_NAME]})),
            on="fips",
            how="left",
        )
    )
    bad = names.filter(pl.col("area_name") != pl.col("dim_name"))
    if bad.height or names.height != NUM_GEORGIA_COUNTIES + 1:
        raise ValueError(f"FIPS/name disagreements: {bad.head(5).rows()}")


def read_topic(spec: AtlasTopic, manifest: TransformManifest) -> pl.DataFrame:
    """Every pinned window of a topic -> one checked raw frame.

    Adds the manifest notes ``windows`` (per dataset: window, gold year,
    CDC's center year, issued and rows-updated dates) and
    ``bronze_suppressed_cells`` (per gold year).
    """
    frames, notes = [], []
    for w, csv_path, meta_path in bronze_files(spec):
        notes.append(_check_metadata(spec, w, meta_path))
        frames.append(read_window(spec, w, csv_path, meta_path, manifest))
    raw = pl.concat(frames)
    _check_geography(raw)
    manifest.add_note("windows", notes)
    manifest.add_note(
        "bronze_suppressed_cells",
        {
            str(y): n
            for y, n in raw.group_by("year")
            .agg(pl.col("suppressed").sum())
            .sort("year")
            .iter_rows()
        },
    )
    return raw


# =============================================================================
# Bronze -> gold
# =============================================================================


def _map_categoricals(raw: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Sex and race labels -> ``sex`` / ``demographic``, recorded per era."""
    out = []
    for era, part in raw.partition_by("era", as_dict=True).items():
        race_map = RACE_MAPS[era[0]]
        mapped = part.with_columns(
            pl.col("race_label").replace_strict(race_map).alias("demographic"),
            pl.col("sex_label").replace_strict(SEX_MAP).alias("sex"),
        )
        manifest.record_categorical(
            "demographic", race_map, mapped["race_label"], mapped["demographic"]
        )
        manifest.record_categorical("sex", SEX_MAP, mapped["sex_label"], mapped["sex"])
        out.append(mapped)
    return pl.concat(out)


def to_gold(raw: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Checked raw rows -> gold rows (``detail_level`` kept for the export).

    Collision guard, then dedup (a no-op by construction: every file lists
    each location x sex x race once and each window is one gold year; the
    published rate would win if a key ever repeated), then the health
    domain's geography nulling (the state row's ``county_fips`` NULL).
    """
    mapped = _map_categoricals(raw, manifest)
    rows = mapped.with_columns(
        pl.col("fips").alias("county_fips"),
        pl.lit(None, dtype=pl.Utf8).alias("tract_geoid"),
        pl.col("rate").alias(KEY_METRIC),
    )
    gold = pl.concat(
        harmonize_columns(
            [rows.select(STANDARD_COLUMNS)], STANDARD_COLUMNS, TARGET_TYPES
        )
    )
    assert_no_natural_key_collisions(
        gold, natural_keys=NATURAL_KEYS, metric_cols=METRIC_COLUMNS
    )
    # Tie-break: none can fire (one row per key by construction, checked per
    # file); KEY_METRIC keeps a published rate over a suppressed one if it did.
    gold = deduplicate_by_levels(gold, DEDUP_KEYS, sort_col=KEY_METRIC)
    gold = null_aggregate_geography(
        gold,
        detail_level_col="detail_level",
        geography_rules=HEALTH_DOMAIN_CONFIG["detail_level_geography_rules"],
    )
    order = {d: i for i, d in enumerate(DEMOGRAPHIC_ORDER)}
    return gold.sort(
        "year",
        pl.col("demographic").replace_strict(order, return_dtype=pl.Int8),
        "sex",
        "county_fips",
        nulls_last=False,
    )


# =============================================================================
# Facts for prose (read from gold or bronze, never typed in)
# =============================================================================

_RACE_NAMES = {
    "all": "all",
    "white": "white",
    "black": "Black",
    "hispanic": "Hispanic",
    "asian": "Asian",
    "asian_pacific_islander": "Asian and Pacific Islander",
    "multiracial": "multiracial",
    "native_american": "American Indian/Alaska Native",
    "pacific_islander": "Native Hawaiian/Pacific Islander",
}
_SEX_WORDS = {"all": "residents", "male": "men", "female": "women"}
_SEX_ORDER = {s: i for i, s in enumerate(_SEX_WORDS)}
_DEMO_ORDER = {d: i for i, d in enumerate(DEMOGRAPHIC_ORDER)}
_NUMBER_WORDS = {
    1: "one",
    2: "two",
    3: "three",
    4: "four",
    5: "five",
    6: "six",
    7: "seven",
    8: "eight",
    9: "nine",
}


def _join(items: Sequence[str], conj: str = "and", *, serial: bool = False) -> str:
    """``["a", "b", "c"]`` -> ``"a, b and c"`` (``serial``: ``"a, b, and c"``,
    for items that contain the conjunction themselves)."""
    items = list(items)
    if len(items) == 1:
        return items[0]
    comma = "," if serial and len(items) > 2 else ""
    return ", ".join(items[:-1]) + f"{comma} {conj} " + items[-1]


def _count_word(n: int) -> str:
    return _NUMBER_WORDS.get(n, str(n))


@cache
def county_names() -> dict[str, str]:
    """County FIPS -> county name (without "County"), from the dimension."""
    return dict(
        pl.read_parquet(COUNTIES_DIM).select("county_fips", "county_name").iter_rows()
    )


def _place(fips: str | None) -> str:
    return STATE_NAME if fips is None else f"{county_names()[fips]} County"


def county_coverage(gold: pl.DataFrame) -> dict[str, tuple[int, int]]:
    """Counties with a published both-sexes rate, per race group: (min, max)
    over the years that group is published in (its era's years)."""
    counts = (
        gold.filter(pl.col("county_fips").is_not_null() & (pl.col("sex") == "all"))
        .group_by("year", "demographic")
        .agg(pl.col(KEY_METRIC).is_not_null().sum().alias("n"))
        .group_by("demographic")
        .agg(pl.col("n").min().alias("lo"), pl.col("n").max().alias("hi"))
    )
    return {d: (int(lo), int(hi)) for d, lo, hi in counts.iter_rows()}


def state_rate(gold: pl.DataFrame, year: int, demographic: str, sex: str = "all"):
    """Georgia's published rate for one cell (None when withheld)."""
    cell = gold.filter(
        pl.col("county_fips").is_null()
        & (pl.col("year") == year)
        & (pl.col("demographic") == demographic)
        & (pl.col("sex") == sex)
    )
    if cell.height != 1:
        raise ValueError(f"No single Georgia row for {year}/{demographic}/{sex}")
    return cell[KEY_METRIC].item()


def sparse_groups(gold: pl.DataFrame) -> dict[str, dict[str | None, dict[str, list]]]:
    """Where the rarely published race groups are published.

    A group is sparse when no year has a both-sexes rate for more than
    :data:`FEW_COUNTIES` counties. Returns demographic -> place (``None`` =
    Georgia, else county FIPS) -> sex -> years with a published rate, in
    display order (Georgia first, then counties by name); an empty dict is a
    group never published anywhere.
    """
    out: dict[str, dict[str | None, dict[str, list]]] = {}
    for d, (_lo, hi) in sorted(
        county_coverage(gold).items(), key=lambda kv: _DEMO_ORDER[kv[0]]
    ):
        if d == "all" or hi > FEW_COUNTIES:
            continue
        rows = gold.filter(
            (pl.col("demographic") == d) & pl.col(KEY_METRIC).is_not_null()
        ).select("county_fips", "sex", "year")
        places: dict[str | None, dict[str, list]] = {}
        for fips, sex, year in sorted(
            rows.iter_rows(),
            key=lambda r: (
                r[0] is not None,
                county_names().get(r[0], "") if r[0] else "",
                _SEX_ORDER[r[1]],
                r[2],
            ),
        ):
            places.setdefault(fips, {}).setdefault(sex, []).append(year)
        out[d] = places
    return out


def county_where_state_withheld(gold: pl.DataFrame) -> dict[str, dict[str, list]]:
    """Groups with a published county rate where Georgia's is withheld.

    CDC's smoothed (county) and unsmoothed rules differ, so this can happen;
    demographic -> sex -> years (empty when it never does).
    """
    state = gold.filter(pl.col("county_fips").is_null()).select(
        "year", "demographic", "sex", pl.col(KEY_METRIC).alias("state_rate")
    )
    counties = (
        gold.filter(pl.col("county_fips").is_not_null())
        .group_by("year", "demographic", "sex")
        .agg(pl.col(KEY_METRIC).is_not_null().sum().alias("n_counties"))
    )
    cells = (
        counties.join(state, on=["year", "demographic", "sex"])
        .filter(pl.col("state_rate").is_null() & (pl.col("n_counties") > 0))
        .sort("demographic", "sex", "year")
    )
    out: dict[str, dict[str, list]] = {}
    for d, s, y in cells.select("demographic", "sex", "year").iter_rows():
        out.setdefault(d, {}).setdefault(s, []).append(y)
    return out


def _date(epoch_seconds: int) -> date:
    return datetime.fromtimestamp(epoch_seconds, UTC).date()


def window_metadata(spec: AtlasTopic) -> list[dict]:
    """Per window, oldest first: the data source its description names and
    the Socrata ``createdAt`` / ``rowsUpdatedAt`` dates (re-reads the seven
    small metadata JSONs; a description without the data-source sentence
    stops the run)."""
    out = []
    for w, _csv, meta_path in bronze_files(spec):
        meta = json.loads(meta_path.read_bytes())
        found = DATA_SOURCE_RE.search(meta.get("description") or "")
        if found is None:
            raise ValueError(f"{meta_path.name}: no 'Data source: ...' sentence")
        out.append(
            {
                "window": w,
                "data_source": found.group(1),
                "created": _date(meta["createdAt"]),
                "rows_updated": _date(meta["rowsUpdatedAt"]),
            }
        )
    return out


def _fmt_range(lo: int, hi: int) -> str:
    return str(lo) if lo == hi else f"{lo}-{hi}"


def _years_phrase(spec: AtlasTopic, years: Sequence[int]) -> str:
    """``"every year"`` or ``"2017, 2018 and 2021"`` (never a hyphenated
    range, which would read as a window)."""
    if list(years) == spec.years:
        return "every year"
    return _join([str(y) for y in years])


def _cell_text(spec: AtlasTopic, cell: dict) -> str:
    """``"406.8, Black men in Turner County, 2021-2023 (year 2023)"``."""
    d, sex = cell["demographic"], cell["sex"]
    who = _SEX_WORDS[sex] if d == "all" else f"{_RACE_NAMES[d]} {_SEX_WORDS[sex]}"
    return (
        f"{cell[KEY_METRIC]:,.1f}, {who} in {_place(cell['county_fips'])}, "
        f"{spec.window_for_year(cell['year']).label} (year {cell['year']})"
    )


# =============================================================================
# Documented extremes (§4b: extreme-but-conceivable, preserved + pinned)
# =============================================================================

CELL_KEYS = ["year", "county_fips", "demographic", "sex"]


def check_documented_extremes(
    spec: AtlasTopic,
    gold: pl.DataFrame,
    *,
    zero_cells: dict[tuple[int, str, str, str], str],
    zero_text: str,
    highest: dict,
) -> dict:
    """Stop the run if gold's extremes leave the topic's pins; return the
    facts the extremes prose uses.

    ``zero_cells`` maps every published rate of exactly 0, as (year,
    county_fips, demographic, sex), to its county name (empty: no zero is
    published), and ``zero_text`` names them in prose; ``highest`` is the
    highest published rate's cell and value. Each was judged conceivable and
    kept (§4b), so a re-pull that moves them must be looked at again. The
    returned dict also carries the rates above 0 and below
    :data:`LOW_RATE` and the lowest non-zero rate, both read from gold.
    """
    wrong_names = {k: v for k, v in zero_cells.items() if county_names().get(k[1]) != v}
    if wrong_names:
        raise ValueError(f"Zero-cell pins name the wrong county: {wrong_names}")
    if bool(zero_cells) != bool(zero_text):
        raise ValueError("Pin zero cells and their prose together")
    rate = pl.col(KEY_METRIC)
    found = set(gold.filter(rate == 0).select(CELL_KEYS).iter_rows())
    if found != set(zero_cells):
        raise ValueError(
            f"{spec.topic}: zero-rate cells are {sorted(found)}; update the "
            "topic's ZERO_RATE_CELLS and ZERO_RATE_TEXT"
        )
    top = gold.sort(KEY_METRIC, descending=True, nulls_last=True).row(0, named=True)
    if {k: top[k] for k in highest} != highest:
        raise ValueError(
            f"{spec.topic}: highest rate is { {k: top[k] for k in highest} }; "
            "update the topic's HIGHEST_RATE"
        )
    low = gold.filter((rate > 0) & (rate < LOW_RATE))
    groups = sorted(low["demographic"].unique().to_list(), key=_DEMO_ORDER.__getitem__)
    lowest = gold.filter(rate > 0).sort(KEY_METRIC, *CELL_KEYS).row(0, named=True)
    return {
        "zero_cells": sorted(zero_cells),
        "zero_text": zero_text,
        "highest": top,
        "lowest_above_zero": lowest,
        "low": {
            "n": low.height,
            "groups": [_RACE_NAMES[g] for g in groups],
            "cells": low.select(*CELL_KEYS, KEY_METRIC)
            .sort("year", "county_fips")
            .rows(),
        },
    }


def _cell_condition(year: int, fips: str, demographic: str, sex: str) -> str:
    return (
        f"(year = {year} AND county_fips = '{fips}' AND demographic = "
        f"'{demographic}' AND sex = '{sex}')"
    )


def extremes_quality_check(zero_cells: dict[tuple[int, str, str, str], str]) -> dict:
    """The zero pin on gold: exactly the documented zero cells, or none."""
    if not zero_cells:
        return {
            "name": "no_rate_is_zero",
            "description": (
                "No published rate is 0 (the limitations and the key metric's "
                "description say so)."
            ),
            "dimension": "accuracy",
            "query": f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} = 0",
            "mustBe": 0,
        }
    cells_sql = " OR ".join(_cell_condition(*k) for k in zero_cells)
    groups = sorted({k[2] for k in zero_cells}, key=_DEMO_ORDER.__getitem__)
    return {
        "name": "zero_rates_only_at_the_documented_cells",
        "description": (
            f"Exactly {len(zero_cells)} published rates are 0, at the cells the "
            f"key metric's description names (small "
            f"{_join([_RACE_NAMES[g] for g in groups])} county groups, preserved "
            "as CDC publishes them)."
        ),
        "dimension": "accuracy",
        "query": (
            f"SELECT ABS(COUNT(*) FILTER (WHERE {KEY_METRIC} = 0) - "
            f"{len(zero_cells)}) + COUNT(*) FILTER (WHERE {KEY_METRIC} = 0 "
            f"AND NOT ({cells_sql})) FROM {{object}}"
        ),
        "mustBe": 0,
    }


def add_manifest_notes(
    manifest: TransformManifest, gold: pl.DataFrame, extremes: dict
) -> None:
    """The gold facts the prose states, on the manifest for the reviews."""
    cell_and_rate = [*CELL_KEYS, KEY_METRIC]
    manifest.add_note(
        "documented_extremes",
        {
            "zero_rate_cells": [list(k) for k in extremes["zero_cells"]],
            "highest_rate": {k: extremes["highest"][k] for k in cell_and_rate},
            "lowest_rate_above_0": {
                k: extremes["lowest_above_zero"][k] for k in cell_and_rate
            },
            f"rates_above_0_below_{LOW_RATE:g}": extremes["low"]["cells"],
        },
    )
    manifest.add_note(
        "county_published_where_georgia_withheld", county_where_state_withheld(gold)
    )
    manifest.add_note(
        "county_coverage_both_sexes",
        {d: list(v) for d, v in sorted(county_coverage(gold).items())},
    )


# =============================================================================
# Contract prose
# =============================================================================


def _years_text(spec: AtlasTopic) -> str:
    """``"2017-2021, 2023 and 2024"``: consecutive runs collapsed."""
    years = spec.years
    runs: list[list[int]] = []
    for y in years:
        if runs and y == runs[-1][-1] + 1:
            runs[-1].append(y)
        else:
            runs.append([y])
    parts = [str(r[0]) if len(r) == 1 else f"{r[0]}-{r[-1]}" for r in runs]
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def _missing_windows(spec: AtlasTopic) -> list[Window]:
    """Windows data.cdc.gov has no dataset for, between the first and the
    last pinned."""
    have = {w.year for w in spec.windows}
    return [
        Window(y - 2, y, "")
        for y in range(spec.windows[0].year, spec.windows[-1].year + 1)
        if y not in have
    ]


def _latest(spec: AtlasTopic) -> Window:
    return spec.windows[-1]


def year_description(spec: AtlasTopic) -> str:
    """The ``year`` column description.

    Never pairs an "N-year" phrase with the word for shared years (checked
    here): the ACS wording rule of
    ``src/mcp/planning.overlapping_period_years`` would read that as a survey
    estimate were the contract ``year_window`` (:data:`YEAR_WINDOW`), which
    planning reads first, ever dropped.
    """
    last = _latest(spec)
    missing = _missing_windows(spec)
    gap = (
        " (" + ", ".join(f"no {m.label} window on data.cdc.gov" for m in missing) + ")"
        if missing
        else ""
    )
    text = (
        f"Last year of CDC's three-year window: {last.year} = deaths in "
        f"{last.label} (CDC labels that window {last.center}, its center "
        "year). Each rate averages its three years, so it is not a single-year "
        "value, and consecutive years share two of their three years. Years: "
        f"{_years_text(spec)}{gap}. See year_meaning."
    )
    if _N_YEAR.search(text) and _OVERLAP.search(text):
        raise ValueError(f"year description would trigger the ACS wording: {text!r}")
    return text


def year_meaning(spec: AtlasTopic) -> str:
    """The ``year_meaning`` contract sentence(s)."""
    last = _latest(spec)
    windows = "; ".join(f"{w.year} = {w.label}" for w in spec.windows)
    layers = ARCGIS_ONLY_WINDOWS.get(spec.topic, {})
    gaps = []
    for m in _missing_windows(spec):
        posted = (
            " (CDC posted that window only as an ArcGIS Living Atlas map layer, "
            "not used here)"
            if m.label in layers
            else ""
        )
        gaps.append(
            f" data.cdc.gov has no {m.label} dataset{posted}, so there is no {m.year}."
        )
    return (
        f"year labels the last year of a 3-year window of {spec.condition} "
        f"deaths: {windows}. Every rate averages the window's three years; "
        f"CDC labels each window by its center year ({last.center} for "
        f"{last.label}), this table by its end year, as for other pooled "
        "periods on the platform. Consecutive windows share two of their three "
        f"years, so two years are never independent annual change.{''.join(gaps)}"
    )


def limitations_lead(spec: AtlasTopic) -> str:
    """The opening sentences of ``limitations``: model, ages and windows.

    Data Talk's narrator reads ``limitations`` only up to the last full stop
    before character 500 (``src/datatalk/answerer._truncate_at_sentence``),
    so these must come first and stay under that (:func:`limitations`
    checks it).
    """
    last = _latest(spec)
    missing = _missing_windows(spec)
    gap = (
        "; there is no "
        + " or ".join(f"{m.label} window (no {m.year})" for m in missing)
        if missing
        else ""
    )
    return (
        f"{spec.condition_title} death rates here are modeled estimates for "
        "adults 35 and older: CDC age-standardizes every rate and spatially "
        "smooths county rates, borrowing deaths from neighboring counties (the "
        "Georgia row is not smoothed). Each year is a 3-year window named by "
        f"its last year ({last.year} = {last.label} deaths), and consecutive "
        "windows share two of their three years, so they are not an annual "
        f"series{gap}."
    )


def method_sentence(spec: AtlasTopic) -> str:
    """Age standard, ICD codes, smoothing, and what stays the same between
    releases (the description lead and ICD codes ``_check_metadata`` pins in
    every window)."""
    return (
        "Rates are deaths per 100,000 adults 35 and older a year, directly "
        "age-standardized to the 2000 U.S. standard population, from death "
        f"certificates (NVSS; ICD-10 {spec.icd10}); county rates are smoothed "
        "with a Local Empirical Bayes method. Every window's dataset "
        "description states the same method (3-year average, age-standardized, "
        "county rates spatially smoothed), and its metadata the same ICD "
        "codes; CDC's statistical methods page names one age standard and one "
        "smoother and mentions no change between releases. The one change "
        "found in the rows between windows is the race groups (below)."
    )


def _month_span(dates: Sequence[date]) -> str:
    """``"January-February 2025"`` (or one month, or across years)."""
    first, last = min(dates), max(dates)
    if (first.year, first.month) == (last.year, last.month):
        return first.strftime("%B %Y")
    if first.year == last.year:
        return f"{first.strftime('%B')}-{last.strftime('%B %Y')}"
    return f"{first.strftime('%B %Y')} to {last.strftime('%B %Y')}"


def _windows_phrase(spec: AtlasTopic, windows: list[Window]) -> str:
    """``"the five windows 2015-2017 through 2019-2021"`` for a run of
    consecutive pinned windows, else the labels listed."""
    idx = [spec.windows.index(w) for w in windows]
    if len(windows) > 2 and idx == list(range(idx[0], idx[0] + len(idx))):
        return (
            f"the {_count_word(len(windows))} windows {windows[0].label} "
            f"through {windows[-1].label}"
        )
    noun = "window" if len(windows) == 1 else "windows"
    return f"the {_join([w.label for w in windows])} {noun}"


def release_notes(spec: AtlasTopic) -> str:
    """What differs between the window datasets' metadata, read from bronze:
    the data source each description names, and windows whose rows
    data.cdc.gov shows updated long after the dataset was created."""
    meta = window_metadata(spec)
    notes = []
    base = meta[0]["data_source"]
    other: dict[str, list[Window]] = {}
    for m in meta:
        if m["data_source"] != base:
            other.setdefault(m["data_source"], []).append(m["window"])
    if other:
        clauses = [
            f"the {_join([w.label for w in ws])} "
            f"{'one gives' if len(ws) == 1 else 'ones give'} '{source}'"
            for source, ws in other.items()
        ]
        notes.append(
            f"Each window's dataset description gives its data source as "
            f"'{base}', but {_join(clauses)}."
        )
    updated = [
        m for m in meta if (m["rows_updated"] - m["created"]).days > REPOST_GAP_DAYS
    ]
    if updated:
        windows = [m["window"] for m in updated]
        notes.append(
            f"On data.cdc.gov the rows of {_windows_phrase(spec, windows)} were "
            f"last updated in {_month_span([m['rows_updated'] for m in updated])}, "
            "after those datasets were first posted (whether values changed then "
            "cannot be told)."
        )
    return " ".join(notes)


def covid_sentence(spec: AtlasTopic) -> str:
    """Which gold years' windows contain pandemic years, from the pins."""
    first, last = PANDEMIC_YEARS
    pandemic = [str(y) for y in range(first, last + 1)]
    hit = [w for w in spec.windows if w.start <= last and w.end >= first]
    pre = [w for w in spec.windows if w.end < first]
    if not hit:
        return ""
    text = (
        f"Years {_join([str(w.year) for w in hit])} (windows {hit[0].label} "
        f"through {hit[-1].label}) include COVID-19 pandemic years "
        f"({_join(pandemic, 'or')})"
    )
    if pre:
        verb = "is" if len(pre) == 1 else "are"
        text += f"; only {_join([str(w.year) for w in pre])} {verb} pre-pandemic"
    return text + "."


def method_text(spec: AtlasTopic) -> str:
    """The method, the topic's own release notes and the pandemic years."""
    return " ".join(
        part
        for part in [method_sentence(spec), release_notes(spec), covid_sentence(spec)]
        if part
    )


def _era_group_count(era: str) -> int:
    """Race groups in an era besides ``all`` and ``hispanic``."""
    return len(set(RACE_MAPS[era].values()) - {"all", "hispanic"})


def race_sentence(spec: AtlasTopic) -> str:
    """The race groups and the change between the two group lists."""
    first_single = spec.window_for_year(FIRST_SINGLE_RACE_YEAR)
    last_bridged = max(w for w in spec.windows if w.year < FIRST_SINGLE_RACE_YEAR)
    return (
        "Race groups: hispanic is Hispanic of any race and every other group "
        "is non-Hispanic, as CDC's atlas shows them (the window files do not "
        f"say so). Through {last_bridged.label} (year {last_bridged.year}) the "
        f"files have {_count_word(_era_group_count(BRIDGED_RACE))} race groups "
        "besides Hispanic, with Asian and Pacific Islander combined "
        f"(asian_pacific_islander); from {first_single.label} (year "
        f"{FIRST_SINGLE_RACE_YEAR}) {_count_word(_era_group_count(SINGLE_RACE))}, "
        "with asian, pacific_islander and multiracial separate. Race-specific "
        "rates are not comparable across that change (the all-race rates are), "
        "and never add or compare asian_pacific_islander with asian."
    )


def inference_sentence(spec: AtlasTopic) -> str:
    """Our reading of the race-group change (CDC does not state it)."""
    return (
        "That the change is a switch from bridged-race to single-race groups "
        "is our inference from the group lists; CDC's window datasets do not "
        "state it."
    )


def multiracial_text(spec: AtlasTopic, gold: pl.DataFrame) -> str:
    """Georgia's multiracial rate and what the county multiracial rates do.

    Every figure is read from gold. Georgia's latest published multiracial
    rate must be below the all-race rate (the run stops otherwise, since the
    explanation would not hold); the county rates are described as they are,
    including any above their county's all-race rate.
    """
    rate = pl.col(KEY_METRIC)
    multi = gold.filter((pl.col("demographic") == "multiracial") & rate.is_not_null())
    parts = []
    state_years = (
        multi.filter(pl.col("county_fips").is_null() & (pl.col("sex") == "all"))["year"]
        .sort()
        .to_list()
    )
    if state_years:
        y = state_years[-1]
        state_multi, total = (
            state_rate(gold, y, "multiracial"),
            state_rate(gold, y, "all"),
        )
        others = gold.filter(
            pl.col("county_fips").is_null()
            & (pl.col("year") == y)
            & (pl.col("sex") == "all")
            & ~pl.col("demographic").is_in(["all", "multiracial"])
            & rate.is_not_null()
        )[KEY_METRIC]
        if not state_multi < total:
            raise ValueError(f"Georgia's {y} multiracial rate is not below all races")
        where = (
            "the lowest of any group's"
            if state_multi < others.min()
            else "below the all-race rate"
        )
        parts.append(
            f"Georgia's multiracial rate is {where} "
            f"({spec.window_for_year(y).label}: {state_multi:.1f} against "
            f"{total:.1f} for all races), probably because death certificates "
            "record more than one race less often than population estimates "
            "do (our reading)."
        )
    else:
        parts.append("Georgia's multiracial rate is never published.")
    counties = multi.filter(pl.col("county_fips").is_not_null())
    if counties.height:
        all_race = gold.filter(
            pl.col("county_fips").is_not_null() & (pl.col("demographic") == "all")
        ).select("year", "county_fips", "sex", rate.alias("all_rate"))
        above = counties.join(all_race, on=["year", "county_fips", "sex"]).filter(
            rate > pl.col("all_rate")
        )
        top = counties.sort(KEY_METRIC, *CELL_KEYS, descending=True).row(0, named=True)
        n_above = above.height
        above_text = (
            "none is above the all-race rate of its county, sex and year"
            if n_above == 0
            else f"{_count_word(n_above)} "
            f"{'is' if n_above == 1 else 'are'} above the all-race rate of "
            "the same county, sex and year"
        )
        parts.append(
            f"The {counties.height} published county multiracial rates (in "
            f"{counties['county_fips'].n_unique()} counties) range from "
            f"{counties[KEY_METRIC].min():.1f} to {top[KEY_METRIC]:.1f} "
            f"({_SEX_WORDS[top['sex']]} in {_place(top['county_fips'])}, "
            f"{spec.window_for_year(top['year']).label}), and {above_text}."
        )
    parts.append("Don't compare multiracial rates with other groups.")
    return " ".join(parts)


def _place_publication(spec: AtlasTopic, fips: str | None, by_sex: dict) -> str:
    """``"Georgia (both sexes in every year, men in 2017 and 2018)"``."""
    words = {"all": "both sexes", "male": "men", "female": "women"}
    sexes = sorted(by_sex.items(), key=lambda kv: _SEX_ORDER[kv[0]])
    detail = ", ".join(f"{words[s]} in {_years_phrase(spec, ys)}" for s, ys in sexes)
    return f"{_place(fips)} ({detail})"


def _sparse_text(spec: AtlasTopic, sparse: dict) -> str:
    """Where each sparse group is published; the never-published together."""
    nowhere = [_RACE_NAMES[d] for d, places in sparse.items() if not places]
    clauses = []
    for d, places in sparse.items():
        if places:
            where = _join(
                [_place_publication(spec, f, by_sex) for f, by_sex in places.items()]
            )
            verb = "rates are published" if not clauses else "rates"
            clauses.append(f"{_RACE_NAMES[d]} {verb} only for {where}")
    if nowhere:
        clauses.append(f"{_join(nowhere)} rates are never published, Georgia included")
    return "; ".join(clauses)


def suppression_sentence(spec: AtlasTopic, gold: pl.DataFrame) -> str:
    """CDC's withheld rates, county coverage per race group, and where the
    sparse groups are published (all from gold)."""
    cov = county_coverage(gold)
    sparse = sparse_groups(gold)
    published = [
        f"{_RACE_NAMES[d]} {_fmt_range(*cov[d])}"
        for d in DEMOGRAPHIC_ORDER
        if d != "all" and d in cov and d not in sparse
    ]
    sparse_text = _sparse_text(spec, sparse)
    return (
        "CDC withholds a rate ('Insufficient Data') where too few deaths or "
        "people over the window make it unreliable: NULL here, never filled in "
        "or derived. The all-race, both-sexes rate is published for Georgia and "
        "every county in every year. Counties with a both-sexes rate, by "
        f"group (fewest-most over the years): {', '.join(published)}."
        + (f" {sparse_text[0].upper()}{sparse_text[1:]}." if sparse_text else "")
    )


def withheld_state_text(cells: dict[str, dict[str, list]]) -> str:
    """Prose for :func:`county_where_state_withheld` ("" when there are
    none)."""
    if not cells:
        return ""
    parts = [
        f"{_RACE_NAMES[d]} {_SEX_WORDS[s]} ({_join([str(y) for y in years])})"
        for d, by_sex in sorted(cells.items(), key=lambda kv: _DEMO_ORDER[kv[0]])
        for s, years in sorted(by_sex.items(), key=lambda kv: _SEX_ORDER[kv[0]])
    ]
    return (
        "CDC's rules for a smoothed county rate and an unsmoothed rate differ "
        "(see the rate's null_meaning), so a county rate can be published where "
        f"Georgia's for the same group is withheld: {_join(parts)}."
    )


def _low_and_high(spec: AtlasTopic, extremes: dict) -> tuple[str, str]:
    """The low end (zeros or the lowest rate) and the highest, as prose."""
    low = extremes["low"]
    if extremes["zero_cells"]:
        low_text = extremes["zero_text"]
        if low["n"]:
            low_text += (
                f", and {low['n']} more are above 0 but below {LOW_RATE:g} per "
                f"100,000, all for small {_join(low['groups'], 'or', serial=True)} "
                "groups"
            )
    else:
        low_text = "no rate is 0"
        if low["n"] > 1:
            low_text += (
                f", {low['n']} are below {LOW_RATE:g} per 100,000, all for small "
                f"{_join(low['groups'], 'or', serial=True)} groups"
            )
        low_text += (
            f", and the lowest is {_cell_text(spec, extremes['lowest_above_zero'])}"
        )
    return low_text, f"the highest is {_cell_text(spec, extremes['highest'])}"


def _zero_reading(spec: AtlasTopic) -> str:
    return (
        f"a model estimate for a group with no or almost no {spec.condition} "
        "deaths over the three years (our reading of the method), not a "
        "measured absence of risk"
    )


def extremes_sentence(spec: AtlasTopic, extremes: dict) -> str:
    """The zeros or the lowest rate, the near-zero count and the highest."""
    low_text, high_text = _low_and_high(spec, extremes)
    lead = (
        "Small groups can get extreme smoothed estimates, kept as CDC "
        f"publishes them: {low_text}"
    )
    if extremes["zero_cells"]:
        return f"{lead}. A 0 is {_zero_reading(spec)}; {high_text}."
    return f"{lead}; {high_text}."


def _extremes_description(spec: AtlasTopic, extremes: dict) -> str:
    """The extremes for the key metric's description."""
    low_text, high_text = _low_and_high(spec, extremes)
    if extremes["zero_cells"]:
        low_text = f"{extremes['zero_text']}, each {_zero_reading(spec)}"
    return (
        " Small groups can get extreme estimates, preserved as CDC publishes "
        f"them: {low_text}; {high_text}."
    )


def reliability_rules_text() -> str:
    """CDC's rules for publishing a rate (statistical methods page, read in
    its Wayback copy: the live page's list items do not extract)."""
    return (
        "CDC's statistical methods page sets the rules: a smoothed county rate "
        "needs, over the three years, at least one of 20 deaths in the county "
        "and its adjacent counties, 16 deaths in the county, or 5,000 "
        "population-years in the county, and also at least 6 population-years "
        "in each age group with a death, more population-years than deaths in "
        "each age group, and at least 100 population-years; an unsmoothed "
        "county rate needs at least 20 deaths and 100 population-years, the "
        "rule we take to cover the unsmoothed Georgia row (the page states it "
        "for counties)."
    )


#: The key metric's ``null_meaning``: CDC's reliability rules.
NULL_MEANING = (
    "Withheld by CDC ('~', Insufficient Data): too few deaths or people in "
    "this place and group over the three years for a reliable rate. "
    f"{reliability_rules_text()} Not a zero, and never estimated or filled in "
    "here."
)


def pooling_sentence(spec: AtlasTopic) -> str:
    """No counts or population: no pooling, no sums or averages."""
    return (
        "No deaths, population or confidence interval is published, so county "
        "rates cannot be summed, averaged or pooled into a regional rate, and "
        "the Georgia row (computed from all Georgia deaths, unsmoothed) is not "
        "an average of its counties. A smoothed county rate is pulled toward "
        "its neighbors', most for small counties and groups. Male and female "
        "rates are each age-standardized, so the both-sexes rate is not their "
        "average."
    )


def oasis_sentence(spec: AtlasTopic, oasis_cause: str) -> str:
    """Not comparable with OASIS's raw rates for the same cause."""
    return (
        "Not comparable head to head with OASIS's deaths by cause "
        f"(health/oasis/deaths_by_cause_nchs_rankable, {oasis_cause}): those "
        "are single-year, all-age rates, unsmoothed and with counts; these "
        "are smoothed 3-year rates for adults 35 and older."
    )


def trends_sentence(spec: AtlasTopic) -> str:
    """CDC's separate 2000-2019 annual series is not here."""
    return (
        "CDC's separate 2000-2019 annual county series (a Bayesian "
        "spatiotemporal model, age bands 35-64 and 65+, a 2010 standard "
        "population) is a different product and not in this table."
    )


def limitations(
    spec: AtlasTopic, gold: pl.DataFrame, *, oasis_cause: str, extremes: dict
) -> str:
    """The whole ``limitations`` text: the lead first, then the detail.

    Stops the run unless Data Talk's cut (the last full stop before
    character 500) is exactly :func:`limitations_lead`.
    """
    lead = limitations_lead(spec)
    withheld = withheld_state_text(county_where_state_withheld(gold))
    text = " ".join(
        part
        for part in [
            lead,
            method_text(spec),
            race_sentence(spec),
            inference_sentence(spec),
            multiracial_text(spec, gold),
            suppression_sentence(spec, gold),
            withheld,
            extremes_sentence(spec, extremes),
            pooling_sentence(spec),
            oasis_sentence(spec, oasis_cause),
            trends_sentence(spec),
            "tract_geoid is always NULL.",
        ]
        if part
    )
    seen = _truncate_at_sentence(text, 500)
    if seen != lead:
        raise ValueError(f"Data Talk's limitations cut is not the lead: {seen!r}")
    return text


def usage_text(spec: AtlasTopic) -> str:
    """The ``usage`` contract text (with the "estimate" wording health
    CLAUDE.md asks of model-based sources)."""
    last = _latest(spec)
    return (
        "Star-schema fact table at state and county grain. Join the counties "
        "dimension on county_fips (NULL on the Georgia row) and the "
        "demographics dimension on demographic; tract_geoid is always NULL. "
        "Pin demographic = 'all' and sex = 'all' for the overall rate (both "
        "are totals). Compare places within one year: the latest is "
        f"{last.year} ({last.label}). Read years as 3-year windows that share "
        "two years with their neighbors, never as annual change. Never sum or "
        "average rates across counties, races or sexes; for Georgia read the "
        "state row. Race groups differ before and from "
        f"{FIRST_SINGLE_RACE_YEAR} (asian_pacific_islander, then asian, "
        "pacific_islander and multiracial). Read directly with DuckDB over "
        "Parquet. Every rate is CDC's modeled estimate (age-standardized; "
        "county rates spatially smoothed), not deaths divided by population."
    )


def source_text(spec: AtlasTopic, retrieved: str) -> str:
    """The contract ``source`` (never names an "N-year estimates" product)."""
    # The text before the first "(" becomes the contract's source tag.
    first, last = spec.windows[0], spec.windows[-1]
    ids = ", ".join(f"{w.label} {w.dataset_id}" for w in spec.windows)
    return (
        "Centers for Disease Control and Prevention, Division for Heart "
        "Disease and Stroke Prevention, Interactive Atlas of Heart Disease and "
        f"Stroke (data.cdc.gov): '{spec.title_template.format(w='{window}')}', "
        f"one dataset per window, {first.label} through {last.label} ({ids}); "
        "Georgia rows. Data source: National Vital Statistics System. "
        f"Retrieved {retrieved}"
    )


# =============================================================================
# Column declarations
# =============================================================================


def _sparse_column_note(sparse: dict) -> str:
    """The sparse groups for the ``demographic`` description (codes)."""
    if not sparse:
        return ""
    nowhere = [d for d, places in sparse.items() if not places]
    clauses = []
    for d, places in sparse.items():
        if places:
            where = _join([_place(f) for f in places])
            verb = "rates are published" if not clauses else "rates"
            clauses.append(f"{d} {verb} only for {where}")
    if nowhere:
        clauses.append(
            f"{_join(nowhere)} rates are withheld on every Georgia and county "
            "row in every year"
        )
    return f" {'; '.join(clauses)}; the withheld rows are kept, NULL."


def column_declarations(
    spec: AtlasTopic,
    example_rate: float,
    *,
    gold: pl.DataFrame | None = None,
    extremes: dict | None = None,
) -> list[dict]:
    """Every column of the shared gold schema, in ``STANDARD_COLUMNS`` order.

    With ``gold`` the ``demographic`` description says where the sparse
    groups are published; with ``extremes`` (from
    :func:`check_documented_extremes`) the key metric's description names
    the documented extremes.
    """
    cond = spec.condition
    first = FIRST_SINGLE_RACE_YEAR
    sparse_note = _sparse_column_note(sparse_groups(gold)) if gold is not None else ""
    extremes_note = _extremes_description(spec, extremes) if extremes else ""
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": _latest(spec).year,
            "description": year_description(spec),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": "13121",
            "description": (
                "5-digit county FIPS code of the decedents' county of "
                "residence (FK to the counties dimension). NULL on the Georgia "
                "(state) row."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": (
                "Always NULL: CDC's atlas windows are by county. Kept for the "
                "health domain's standard key shape."
            ),
            "null_meaning": "Always NULL (state and county rows only).",
        },
        {
            "name": "demographic",
            "type": "string",
            "nullable": False,
            "validValues": DEMOGRAPHIC_ORDER,
            "example": "black",
            "short_description": (
                "Race/ethnicity: 'all', Hispanic, or a non-Hispanic race group."
            ),
            "description": (
                "Race and ethnicity (FK to the demographics dimension, "
                "category race), CDC's groups: 'all' is every race, Hispanic "
                "included; 'hispanic' is Hispanic of any race; 'white', "
                "'black', 'native_american' (American Indian/Alaska Native), "
                "'asian_pacific_islander', 'asian', 'pacific_islander' (Native "
                "Hawaiian/Other Pacific Islander) and 'multiracial' (more than "
                "one race) are non-Hispanic, as CDC's atlas shows them. Years "
                f"before {first} carry "
                f"{_count_word(_era_group_count(BRIDGED_RACE))} race groups "
                "besides hispanic (asian_pacific_islander combined); from "
                f"{first} {_count_word(_era_group_count(SINGLE_RACE))} (asian, "
                "pacific_islander and multiracial apart), never both in one "
                f"year, so race-specific rates before {first} and from {first} "
                "on are not directly comparable. Crossed with sex, which is its "
                "own column. Rates are per group and never add up to 'all'."
                f"{sparse_note}"
            ),
        },
        {
            "name": "sex",
            "type": "string",
            "nullable": False,
            "validValues": list(SEX_MAP.values()),
            "example": "female",
            "short_description": "Sex: 'all' (both sexes), 'male' or 'female'.",
            "description": (
                "Sex: 'all' (both sexes), 'male' or 'female', crossed with "
                "every race group. Each is age-standardized on its own, so the "
                "'all' rate is not the average of the male and female rates."
            ),
        },
        {
            "name": KEY_METRIC,
            "type": "float64",
            "unit": "rate_per_population",
            "key_metric": True,
            "label": f"{spec.condition_title} Death Rate per 100,000 (Age 35+)",
            "example": example_rate,
            "null_meaning": NULL_MEANING,
            "short_description": (
                f"{spec.condition_title} deaths per 100,000 adults 35+ a year, "
                "age-standardized, 3-year average (county rates smoothed)."
            ),
            "description": (
                f"{spec.condition_title} deaths per 100,000 adults aged 35 "
                "and older per year over the 3-year window, directly "
                "age-standardized to the 2000 U.S. standard population, as "
                "CDC's Division for Heart Disease and Stroke Prevention "
                f"publishes it (NVSS death certificates, ICD-10 {spec.icd10}). "
                "County rates are spatially smoothed (a Local Empirical Bayes "
                "estimate borrowing from neighboring counties, which steadies "
                "small counties and pulls them toward their neighbors); the "
                "Georgia rate is not smoothed. A modeled estimate: no deaths, "
                "population or interval is published, so it cannot be pooled "
                f"across places. Not comparable with all-age, single-year {cond} "
                f"death rates (OASIS).{extremes_note}"
            ),
        },
    ]


# =============================================================================
# Shared quality checks (§15b)
# =============================================================================


def _in_list(values: Sequence[object]) -> str:
    return ", ".join(f"'{v}'" if isinstance(v, str) else str(v) for v in values)


def shared_quality_checks(spec: AtlasTopic) -> list[dict]:
    """Cross-column invariants both atlas topics hold (structure, eras,
    nested publication). A topic adds its own beside these."""
    bridged = ERA_DEMOGRAPHICS[BRIDGED_RACE]
    single = ERA_DEMOGRAPHICS[SINGLE_RACE]
    first = FIRST_SINGLE_RACE_YEAR
    cell = "year, county_fips, sex"
    return [
        {
            "name": "one_state_and_159_county_rows_per_year_demographic_sex",
            "description": (
                "Every year x demographic x sex has one Georgia row and one row "
                "for each of the 159 counties (CDC lists every county for every "
                "group; withheld rates are NULL, never missing rows)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, demographic, sex FROM "
                "{object} GROUP BY year, demographic, sex HAVING COUNT(*) <> "
                f"{NUM_GEORGIA_COUNTIES + 1} OR COUNT(county_fips) <> "
                f"{NUM_GEORGIA_COUNTIES} OR COUNT(DISTINCT county_fips) <> "
                f"{NUM_GEORGIA_COUNTIES})"
            ),
            "mustBe": 0,
        },
        {
            "name": "tract_geoid_always_null",
            "description": "CDC's atlas windows are by county: no tract rows.",
            "dimension": "consistency",
            "query": "SELECT COUNT(*) FROM {object} WHERE tract_geoid IS NOT NULL",
            "mustBe": 0,
        },
        {
            "name": "years_are_the_pinned_window_end_years",
            "description": (
                f"year is the end year of a pinned CDC window: {_years_text(spec)}."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE year NOT IN "
                f"({_in_list(spec.years)})"
            ),
            "mustBe": 0,
        },
        {
            "name": "race_groups_follow_each_years_convention",
            "description": (
                f"Years before {first} carry exactly the bridged-race groups "
                f"({', '.join(bridged)}) and years from {first} exactly the "
                f"single-race groups ({', '.join(single)}), each with all three "
                "sexes: asian_pacific_islander never appears with asian or "
                "pacific_islander in one year (§5a/§5b)."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, COUNT(DISTINCT demographic)"
                " AS n_demo, COUNT(DISTINCT sex) AS n_sex, COUNT(DISTINCT CASE"
                f" WHEN (year < {first} AND demographic NOT IN"
                f" ({_in_list(bridged)})) OR (year >= {first} AND demographic"
                f" NOT IN ({_in_list(single)})) THEN demographic END) AS n_off"
                " FROM {object} GROUP BY year) WHERE n_off > 0 OR n_sex <> 3 OR"
                f" n_demo <> CASE WHEN year < {first} THEN {len(bridged)} ELSE"
                f" {len(single)} END"
            ),
            "mustBe": 0,
        },
        {
            "name": "all_race_both_sexes_rate_published_everywhere",
            "description": (
                "Georgia and every county have a published rate for "
                "demographic = 'all', sex = 'all' in every year (CDC smooths "
                "every county's overall rate)."
            ),
            "dimension": "completeness",
            "query": (
                "SELECT COUNT(*) FROM {object} WHERE demographic = 'all' AND "
                f"sex = 'all' AND {KEY_METRIC} IS NULL"
            ),
            "mustBe": 0,
        },
        {
            "name": "group_rate_published_only_where_all_race_rate_is",
            "description": (
                "A race group's rate is published only where the all-race rate "
                "of the same place, year and sex is (CDC's reliability rule "
                "never withholds a total and shows a part)."
            ),
            "dimension": "consistency",
            "query": (
                f"SELECT COUNT(*) FROM (SELECT {cell},"
                f" MAX(CASE WHEN demographic = 'all' THEN {KEY_METRIC} END) AS t,"
                f" COUNT(CASE WHEN demographic <> 'all' THEN {KEY_METRIC} END)"
                f" AS n FROM {{object}} GROUP BY {cell}) WHERE t IS NULL AND n > 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "sex_rate_published_only_where_both_sexes_rate_is",
            "description": (
                "A male or female rate is published only where the both-sexes "
                "rate of the same place, year and race group is."
            ),
            "dimension": "consistency",
            "query": (
                "SELECT COUNT(*) FROM (SELECT year, county_fips, demographic,"
                f" MAX(CASE WHEN sex = 'all' THEN {KEY_METRIC} END) AS t,"
                f" COUNT(CASE WHEN sex <> 'all' THEN {KEY_METRIC} END) AS n"
                " FROM {object} GROUP BY year, county_fips, demographic)"
                " WHERE t IS NULL AND n > 0"
            ),
            "mustBe": 0,
        },
        {
            "name": "rate_published_to_one_decimal",
            "description": "CDC publishes rates to 0.1 per 100,000.",
            "dimension": "accuracy",
            "query": (
                f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NOT NULL"
                f" AND ABS({KEY_METRIC} * 10 - ROUND({KEY_METRIC} * 10)) > 1e-6"
            ),
            "mustBe": 0,
        },
    ]

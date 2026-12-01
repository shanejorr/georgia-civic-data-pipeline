"""Country-of-birth vocabulary shared by the DHS OHSS legal-status topics.

Both OHSS topics — ``new_permanent_residents`` (the Top-200-county LPR
workbooks FY2007–FY2024 and Yearbook ``LPRSuppTable 1``) and
``naturalizations`` (Yearbook ``NATZSuppTable1``) — publish a
``country_of_birth`` categorical from the same OHSS country list. This module
is the one place that list is normalised, so the two topics serve the same
enum and a user can put Georgia's new green-card holders next to its new
citizens country by country.

Two layers:

1. **Normalizer** — :func:`country_slug` maps every OHSS spelling observed in
   the 18 county workbooks, the ``LPRSuppTable 1`` COUNTRY block and the
   ``NATZSuppTable1`` COUNTRY block (245 raw labels, measured 2026-09-23) to
   one snake_case slug per country. It absorbs OHSS's renames
   (``Swaziland`` / ``Eswatini (formerly Swaziland)`` / ``Eswatini``;
   ``Macedonia`` / ``North Macedonia (formerly Macedonia)`` /
   ``North Macedonia``; ``Nauru`` / ``Republic of Nauru``), its comma
   inversions (``China, People's Republic`` → ``china``, ``Korea, South`` →
   ``south_korea`` — the spelling the domain's enforcement vocabulary in
   ``deportation_data/_shared.py`` already uses), and footnote digits glued to
   a label (``All other countries2``, ``Other2``). Dissolved states keep their
   own slug (``serbia_and_montenegro``, ``soviet_union``, ``czechoslovakia``,
   ``netherlands_antilles``): OHSS records the country as it stood at the
   person's birth, and folding it into a successor state would invent a
   mapping OHSS never made. The **country** Georgia is ``georgia_country`` —
   never bare ``georgia``, which in this platform is the state.

   ``Unknown``, ``Stateless`` (county workbooks) and ``Non-quota immigrant``
   (FY2007 county workbook only — a legacy admission code, not a place) are
   ``unknown``. OHSS's residual rows (``Other2`` in ``LPRSuppTable 1``,
   ``All other countries2`` in ``NATZSuppTable1`` — countries with fewer than
   100 LPRs / naturalizations nationally) are ``other``.

2. **Served vocabulary** — :data:`SERVED_COUNTRIES`, the countries a gold
   ``country_of_birth`` column names individually; every other slug is served
   as ``other``. :data:`COUNTRY_OF_BIRTH_VALUES` is that list plus ``other``
   and ``unknown``; topics add :data:`ALL` for their total rows.

**How the served list was chosen** (measured 2026-09-23; ranks exclude the
residual and unknown rows): the union of the top 20 countries of birth by
Georgia count in each of three rankings —

- (a) new LPRs, Georgia column of Yearbook 2024 ``LPRSuppTable 1`` (FY2024);
- (b) naturalizations, Georgia column of Yearbook 2024 ``NATZSuppTable1``
  (FY2024);
- (c) new LPRs, the Georgia counties' published cells in the 18 Top-200
  county workbooks, summed FY2007–FY2024.

That union is 26 countries. They cover 79.5% of (a), 74.6% of (b) and 76.7%
of (c) (70–86% of the county cells in every single year). The categorical
budget allows it: 28 served values + ``all`` crossed with the 16 classes of
admission + ``all`` is 29 × 17 = 493 combinations per county-year, well under
the domain's ~3,000. Adding a country is an additive enum change (a minor
contract version bump in every topic that imports this module).

**Fail closed.** Every lookup goes through :func:`country_slug`, which raises
:class:`UnknownCountryLabelError` for a label it has never seen, so a new
OHSS spelling stops the transform instead of silently landing in ``other``.
Add the new label to :data:`_SPECIAL_LABELS` (or :data:`_PLAIN_LABELS` when
its slug is just the label snake-cased) and re-run. Total rows (``Total``)
are not countries and also raise; filter them with :func:`is_total_label`.

Public names are stable: the ``naturalizations`` topic imports this module
unchanged.

The module also holds the OHSS **region-of-birth** vocabulary
(:data:`REGION_OF_BIRTH_MAP`), the Yearbook supplemental tables' REGION block,
which both topics serve as ``region_of_birth``, never crossed with country.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

import polars as pl

ALL = "all"
OTHER = "other"
UNKNOWN = "unknown"


class UnknownCountryLabelError(ValueError):
    """A country-of-birth label this vocabulary has never seen."""


# =============================================================================
# Normalizer: every observed OHSS spelling -> one slug per country
# =============================================================================

# Labels whose slug is not simply the label snake-cased (see module docstring).
# Keys are OHSS spellings with footnote digits already removed.
_SPECIAL_LABELS: dict[str, str] = {
    # Comma inversions. `china` and `south_korea` match the enforcement
    # vocabulary in deportation_data/_shared.py.
    "China, People's Republic": "china",
    "Korea, South": "south_korea",
    "Korea, North": "north_korea",
    "Congo, Democratic Republic": "congo_democratic_republic",
    "Congo, Republic": "congo_republic",
    "Micronesia, Federated States": "micronesia",
    "Virgin Islands, British": "british_virgin_islands",
    "Virgin Islands, U.S.": "us_virgin_islands",
    "Cote d'Ivoire": "cote_divoire",
    "Saint Martin (French)": "saint_martin",
    # Renames across editions (FY2007-16 / FY2017-19 / FY2020+).
    "Swaziland": "eswatini",
    "Eswatini (formerly Swaziland)": "eswatini",
    "Eswatini": "eswatini",
    "Macedonia": "north_macedonia",
    "North Macedonia (formerly Macedonia)": "north_macedonia",
    "North Macedonia": "north_macedonia",
    "Nauru": "nauru",
    "Republic of Nauru": "nauru",  # FY2019 county workbook only
    # Dissolved states keep their own slug (no successor mapping).
    "Serbia and Montenegro (former)": "serbia_and_montenegro",
    "Czechoslovakia (former)": "czechoslovakia",
    "Soviet Union (former)": "soviet_union",
    "Netherlands Antilles (former)": "netherlands_antilles",
    # The country, never the state.
    "Georgia": "georgia_country",
    # Not a country.
    "Unknown": UNKNOWN,
    "Stateless": UNKNOWN,
    "Non-quota immigrant": UNKNOWN,  # FY2007 legacy admission code
    "Other": OTHER,  # LPRSuppTable 1 `Other2`
    "All other countries": OTHER,  # NATZSuppTable1 `All other countries2`
}

# Labels whose slug is the label snake-cased (lower case, apostrophes dropped,
# every other run of non-alphanumerics -> `_`). U.S. territories and the
# United States itself are countries of birth in OHSS tables and stay so.
_PLAIN_LABELS: tuple[str, ...] = (
    "Afghanistan", "Albania", "Algeria", "American Samoa", "Andorra", "Angola",
    "Anguilla", "Antigua and Barbuda", "Argentina", "Armenia", "Aruba", "Australia",
    "Austria", "Azerbaijan", "Bahamas", "Bahrain", "Bangladesh", "Barbados", "Belarus",
    "Belgium", "Belize", "Benin", "Bermuda", "Bhutan", "Bolivia",
    "Bosnia and Herzegovina", "Botswana", "Brazil", "Brunei", "Bulgaria",
    "Burkina Faso", "Burma", "Burundi", "Cabo Verde", "Cambodia", "Cameroon", "Canada",
    "Cayman Islands", "Central African Republic", "Chad", "Chile", "Christmas Island",
    "Colombia", "Comoros", "Cook Islands", "Costa Rica", "Croatia", "Cuba", "Curacao",
    "Cyprus", "Czechia", "Denmark", "Djibouti", "Dominica", "Dominican Republic",
    "Ecuador", "Egypt", "El Salvador", "Equatorial Guinea", "Eritrea", "Estonia",
    "Ethiopia", "Falkland Islands", "Faroe Islands", "Fiji", "Finland", "France",
    "French Polynesia", "Gabon", "Gambia", "Germany", "Ghana", "Gibraltar", "Greece",
    "Greenland", "Grenada", "Guam", "Guatemala", "Guernsey", "Guinea", "Guinea-Bissau",
    "Guyana", "Haiti", "Holy See", "Honduras", "Hong Kong", "Hungary", "Iceland",
    "India", "Indonesia", "Iran", "Iraq", "Ireland", "Isle of Man", "Israel", "Italy",
    "Jamaica", "Japan", "Jersey", "Jordan", "Kazakhstan", "Kenya", "Kiribati",
    "Kosovo", "Kuwait", "Kyrgyzstan", "Laos", "Latvia", "Lebanon", "Lesotho",
    "Liberia", "Libya", "Liechtenstein", "Lithuania", "Luxembourg", "Macau",
    "Madagascar", "Malawi", "Malaysia", "Maldives", "Mali", "Malta",
    "Marshall Islands", "Mauritania", "Mauritius", "Mexico", "Moldova", "Monaco",
    "Mongolia", "Montenegro", "Montserrat", "Morocco", "Mozambique", "Namibia",
    "Nepal", "Netherlands", "New Caledonia", "New Zealand", "Nicaragua", "Niger",
    "Nigeria", "Niue", "Northern Mariana Islands", "Norway", "Oman", "Pakistan",
    "Palau", "Panama", "Papua New Guinea", "Paraguay", "Peru", "Philippines",
    "Pitcairn Islands", "Poland", "Portugal", "Puerto Rico", "Qatar", "Romania",
    "Russia", "Rwanda", "Saint Helena", "Saint Kitts and Nevis", "Saint Lucia",
    "Saint Pierre and Miquelon", "Saint Vincent and the Grenadines", "Samoa",
    "San Marino", "Sao Tome and Principe", "Saudi Arabia", "Senegal", "Serbia",
    "Seychelles", "Sierra Leone", "Singapore", "Sint Maarten", "Slovakia", "Slovenia",
    "Solomon Islands", "Somalia", "South Africa", "South Sudan", "Spain", "Sri Lanka",
    "Sudan", "Suriname", "Sweden", "Switzerland", "Syria", "Taiwan", "Tajikistan",
    "Tanzania", "Thailand", "Timor-Leste", "Togo", "Tonga", "Trinidad and Tobago",
    "Tunisia", "Turkey", "Turkmenistan", "Turks and Caicos Islands", "Tuvalu",
    "Uganda", "Ukraine", "United Arab Emirates", "United Kingdom", "United States",
    "Uruguay", "Uzbekistan", "Vanuatu", "Venezuela", "Vietnam", "Wallis and Futuna",
    "Western Sahara", "Yemen", "Zambia", "Zimbabwe",
)  # fmt: skip

# OHSS total rows (`Total`, twice per supplemental table). Not a country.
TOTAL_LABELS: frozenset[str] = frozenset({"total"})

_FOOTNOTE_DIGITS = re.compile(r"(?<=[A-Za-z).])\d+$")
_WHITESPACE = re.compile(r"\s+")


def clean_label(label: str) -> str:
    """Collapse whitespace and strip a trailing footnote digit (``Other2``)."""
    text = _WHITESPACE.sub(" ", str(label)).strip()
    return _FOOTNOTE_DIGITS.sub("", text).strip()


def _snake(label: str) -> str:
    text = label.casefold().replace("'", "")
    return re.sub(r"[^a-z0-9]+", "_", text).strip("_")


def _build_slug_table() -> dict[str, str]:
    table: dict[str, str] = {}
    for label in _PLAIN_LABELS:
        table[label.casefold()] = _snake(label)
    for label, slug in _SPECIAL_LABELS.items():
        key = label.casefold()
        if key in table:
            raise AssertionError(f"label listed twice: {label!r}")
        table[key] = slug
    return table


# casefolded clean label -> slug
_SLUG_BY_KEY: dict[str, str] = _build_slug_table()

#: Every OHSS label this module knows (clean form, as OHSS spells it).
KNOWN_LABELS: tuple[str, ...] = tuple(sorted({*_PLAIN_LABELS, *_SPECIAL_LABELS}))

#: Every slug the normalizer can emit (named countries, ``other``, ``unknown``).
COUNTRY_SLUGS: frozenset[str] = frozenset(_SLUG_BY_KEY.values())


def is_total_label(label: str | None) -> bool:
    """True for an OHSS ``Total`` row label (which is not a country)."""
    return label is not None and clean_label(label).casefold() in TOTAL_LABELS


def country_slug(label: str) -> str:
    """Map one raw OHSS country-of-birth label to its full-detail slug.

    Raises :class:`UnknownCountryLabelError` for a label outside the observed
    vocabulary (including ``Total`` rows and ``None``).
    """
    if label is None:
        raise UnknownCountryLabelError("country-of-birth label is null")
    slug = _SLUG_BY_KEY.get(clean_label(label).casefold())
    if slug is None:
        raise UnknownCountryLabelError(
            f"unseen OHSS country-of-birth label {label!r}: add it to "
            "_SPECIAL_LABELS or _PLAIN_LABELS in dhs_ohss/_countries.py"
        )
    return slug


# =============================================================================
# Served vocabulary
# =============================================================================

#: Countries served individually (see "How the served list was chosen").
#: Georgia ranks (a) LPR FY2024 / (b) naturalizations FY2024 / (c) county
#: LPR FY2007–FY2024 in the trailing comments.
SERVED_COUNTRIES: tuple[str, ...] = (
    "afghanistan",  # 9 / 28 / 24
    "bangladesh",  # 22 / 18 / 12
    "brazil",  # 10 / 9 / 10
    "burma",  # 36 / 15 / 11
    "china",  # 7 / 8 / 4
    "colombia",  # 8 / 7 / 9
    "cuba",  # 5 / 24 / 23
    "dominican_republic",  # 11 / 10 / 18
    "el_salvador",  # 13 / 12 / 15
    "ethiopia",  # 15 / 11 / 8
    "ghana",  # 16 / 22 / 13
    "guatemala",  # 20 / 20 / 31
    "haiti",  # 27 / 19 / 27
    "honduras",  # 19 / 21 / 30
    "india",  # 2 / 1 / 1
    "iran",  # 26 / 26 / 16
    "jamaica",  # 4 / 4 / 7
    "kenya",  # 21 / 25 / 20
    "mexico",  # 1 / 2 / 2
    "nigeria",  # 6 / 5 / 5
    "pakistan",  # 17 / 14 / 14
    "philippines",  # 18 / 13 / 19
    "south_korea",  # 12 / 6 / 6
    "united_kingdom",  # 24 / 16 / 22
    "venezuela",  # 14 / 17 / 17
    "vietnam",  # 3 / 3 / 3
)

#: The served ``country_of_birth`` enum, excluding the ``all`` total.
COUNTRY_OF_BIRTH_VALUES: list[str] = sorted(SERVED_COUNTRIES) + [OTHER, UNKNOWN]

_SERVED_SET: frozenset[str] = frozenset(SERVED_COUNTRIES)


def served_country(label: str) -> str:
    """Map one raw OHSS label to its served ``country_of_birth`` value.

    A served country keeps its slug; ``unknown`` stays ``unknown``; every
    other country (and OHSS's own residual row) is ``other``. Raises
    :class:`UnknownCountryLabelError` on an unseen label.
    """
    slug = country_slug(label)
    if slug in _SERVED_SET or slug == UNKNOWN:
        return slug
    return OTHER


def served_country_map(labels: Iterable[str | None]) -> dict[str, str]:
    """Effective ``{raw_label: served_value}`` map for the observed labels.

    Pass it as ``map_dict`` to ``TransformManifest.record_categorical`` — the
    manifest checks every observed bronze value against the map's keys, and
    the per-label map is what makes the ``other`` bucket auditable. Nulls are
    skipped; an unseen label (or a ``Total`` row) raises.
    """
    return {
        str(label): served_country(str(label))
        for label in dict.fromkeys(labels)
        if label is not None
    }


def country_of_birth_expr(column: str, labels: Iterable[str | None]) -> pl.Expr:
    """Polars expression mapping ``column`` to the served vocabulary.

    ``labels`` must be the column's observed values (``df[column].unique()``);
    the mapping is strict, so a value missing from them fails the query.
    """
    mapping = served_country_map(labels)
    return pl.col(column).replace_strict(mapping, return_dtype=pl.Utf8)


# ---------------------------------------------------------------------------
# Region of birth (the Yearbook supplemental tables' REGION block)
# ---------------------------------------------------------------------------

#: OHSS world region of birth -> gold ``region_of_birth`` value, in OHSS's
#: order. Both Yearbook supplemental tables (``LPRSuppTable 1`` and
#: ``NATZSuppTable1``) print these seven labels in a REGION block above the
#: COUNTRY block: a second, coarser breakdown of the same total, never crossed
#: with country of birth. OHSS's ``North America`` holds Mexico, Central
#: America and the Caribbean as well as Canada, so it keeps its own slug,
#: distinct from the ACS ``northern_america``. ``Unknown`` is the same OHSS
#: row as the COUNTRY block's ``Unknown``. Strict: a new label is not in the
#: map and stops the transform. ``naturalizations`` carries an identical local
#: copy (pinned equal in ``tests/test_dhs_ohss_countries.py``).
REGION_OF_BIRTH_MAP: dict[str, str] = {
    "Africa": "africa",
    "Asia": "asia",
    "Europe": "europe",
    "North America": "north_america",
    "Oceania": "oceania",
    "South America": "south_america",
    "Unknown": UNKNOWN,
}

#: The served ``region_of_birth`` enum, excluding the ``all`` total.
REGION_OF_BIRTH_PARTS: list[str] = list(REGION_OF_BIRTH_MAP.values())

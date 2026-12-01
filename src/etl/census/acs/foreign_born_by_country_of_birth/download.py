"""Download ACS 5-year B05006 (Place of Birth for the Foreign-Born Population
in the United States), the full group, into bronze.

Feeds ``census/acs/foreign_born_by_country_of_birth`` - the foreign-born
population by world region, sub-region and country (or residual "Other ..."
/ "n.e.c." bucket) of birth, at state / county / unified school district /
tract grain, vintages 2020-2024 (design decision D9).

**The cell list changes by vintage, so it is pinned per era:**

- Era 2020-2021: 168 estimate cells (``B05006_001E``-``_168E``).
- Era 2022-2024: 178 estimate cells (``B05006_001E``-``_178E``). Ten
  countries were added (Bhutan, Burma was relabelled "Burma (Myanmar)",
  Azerbaijan, Georgia, United Arab Emirates, Tanzania, Algeria, Ivory
  Coast, Togo, Marshall Islands, St. Lucia) and every cell from Bhutan
  (``_059E``) onward was RENUMBERED - e.g. India is ``_059E`` in 2020-2021
  but ``_060E`` from 2022, Mexico ``_150E`` vs ``_160E``. A transform must
  join on the pinned LABEL, never on the cell id.

Each era's ids were verified against every vintage's ``groups/B05006.json``
on 2026-09-23 and are re-verified at run time by
:func:`verify_pinned_labels`. E + M pairs = 336 / 356 value variables,
pulled in 7 / 8 <=48-variable batches per (vintage, level).

Outputs: ``data/bronze/census/acs/foreign_born_by_country_of_birth/``
``acs5_{vintage}_{level}_b{n}.json``
(raw API JSON, row 0 = header) + ``_provenance.md``.

Usage:
    uv run python -m src.etl.census.acs.foreign_born_by_country_of_birth.download \\
        [--levels counties,states] [--force] [--skip-label-check]
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from src.etl.census import _api
from src.etl.census.acs._acs import VINTAGES, bronze_file_name

logger = logging.getLogger(__name__)

TABLE = "B05006"
BRONZE_DIR = Path("data/bronze/census/acs/foreign_born_by_country_of_birth")
GROUPS_URL = f"{_api.API_ROOT}/{{vintage}}/acs/acs5/groups/{TABLE}.json"

# Pinned B05006 estimate cells -> Census label per era (the "Estimate!!"
# prefix dropped; "!!" separates hierarchy levels; a trailing ":" marks a
# subtotal partitioned by the cells indented under it).

# Era 2020-2021: 168 cells.
LABEL_BY_CELL_2020: dict[str, str] = {
    "B05006_001": "Total:",
    "B05006_002": "Total:!!Europe:",
    "B05006_003": "Total:!!Europe:!!Northern Europe:",
    "B05006_004": "Total:!!Europe:!!Northern Europe:!!Denmark",
    "B05006_005": "Total:!!Europe:!!Northern Europe:!!Ireland",
    "B05006_006": "Total:!!Europe:!!Northern Europe:!!Norway",
    "B05006_007": "Total:!!Europe:!!Northern Europe:!!Sweden",
    "B05006_008": (
        "Total:!!Europe:!!Northern Europe:!!United Kingdom (inc. Crown Dependencies):"
    ),
    "B05006_009": (
        "Total:!!Europe:!!Northern Europe:!!"
        "United Kingdom (inc. Crown Dependencies):!!"
        "United Kingdom, excluding England and Scotland"
    ),
    "B05006_010": (
        "Total:!!Europe:!!Northern Europe:!!"
        "United Kingdom (inc. Crown Dependencies):!!England"
    ),
    "B05006_011": (
        "Total:!!Europe:!!Northern Europe:!!"
        "United Kingdom (inc. Crown Dependencies):!!Scotland"
    ),
    "B05006_012": "Total:!!Europe:!!Northern Europe:!!Other Northern Europe",
    "B05006_013": "Total:!!Europe:!!Western Europe:",
    "B05006_014": "Total:!!Europe:!!Western Europe:!!Austria",
    "B05006_015": "Total:!!Europe:!!Western Europe:!!Belgium",
    "B05006_016": "Total:!!Europe:!!Western Europe:!!France",
    "B05006_017": "Total:!!Europe:!!Western Europe:!!Germany",
    "B05006_018": "Total:!!Europe:!!Western Europe:!!Netherlands",
    "B05006_019": "Total:!!Europe:!!Western Europe:!!Switzerland",
    "B05006_020": "Total:!!Europe:!!Western Europe:!!Other Western Europe",
    "B05006_021": "Total:!!Europe:!!Southern Europe:",
    "B05006_022": "Total:!!Europe:!!Southern Europe:!!Greece",
    "B05006_023": "Total:!!Europe:!!Southern Europe:!!Italy",
    "B05006_024": "Total:!!Europe:!!Southern Europe:!!Portugal",
    "B05006_025": "Total:!!Europe:!!Southern Europe:!!Portugal!!Azores Islands",
    "B05006_026": "Total:!!Europe:!!Southern Europe:!!Spain",
    "B05006_027": "Total:!!Europe:!!Southern Europe:!!Other Southern Europe",
    "B05006_028": "Total:!!Europe:!!Eastern Europe:",
    "B05006_029": "Total:!!Europe:!!Eastern Europe:!!Albania",
    "B05006_030": "Total:!!Europe:!!Eastern Europe:!!Belarus",
    "B05006_031": "Total:!!Europe:!!Eastern Europe:!!Bosnia and Herzegovina",
    "B05006_032": "Total:!!Europe:!!Eastern Europe:!!Bulgaria",
    "B05006_033": "Total:!!Europe:!!Eastern Europe:!!Croatia",
    "B05006_034": (
        "Total:!!Europe:!!Eastern Europe:!!"
        "Czechoslovakia (includes Czech Republic and Slovakia)"
    ),
    "B05006_035": "Total:!!Europe:!!Eastern Europe:!!Hungary",
    "B05006_036": "Total:!!Europe:!!Eastern Europe:!!Latvia",
    "B05006_037": "Total:!!Europe:!!Eastern Europe:!!Lithuania",
    "B05006_038": "Total:!!Europe:!!Eastern Europe:!!Moldova",
    "B05006_039": "Total:!!Europe:!!Eastern Europe:!!North Macedonia (Macedonia)",
    "B05006_040": "Total:!!Europe:!!Eastern Europe:!!Poland",
    "B05006_041": "Total:!!Europe:!!Eastern Europe:!!Romania",
    "B05006_042": "Total:!!Europe:!!Eastern Europe:!!Russia",
    "B05006_043": "Total:!!Europe:!!Eastern Europe:!!Serbia",
    "B05006_044": "Total:!!Europe:!!Eastern Europe:!!Ukraine",
    "B05006_045": "Total:!!Europe:!!Eastern Europe:!!Other Eastern Europe",
    "B05006_046": "Total:!!Europe:!!Europe, n.e.c.",
    "B05006_047": "Total:!!Asia:",
    "B05006_048": "Total:!!Asia:!!Eastern Asia:",
    "B05006_049": "Total:!!Asia:!!Eastern Asia:!!China:",
    "B05006_050": (
        "Total:!!Asia:!!Eastern Asia:!!China:!!China, excluding Hong Kong and Taiwan"
    ),
    "B05006_051": "Total:!!Asia:!!Eastern Asia:!!China:!!Hong Kong",
    "B05006_052": "Total:!!Asia:!!Eastern Asia:!!China:!!Taiwan",
    "B05006_053": "Total:!!Asia:!!Eastern Asia:!!Japan",
    "B05006_054": "Total:!!Asia:!!Eastern Asia:!!Korea",
    "B05006_055": "Total:!!Asia:!!Eastern Asia:!!Other Eastern Asia",
    "B05006_056": "Total:!!Asia:!!South Central Asia:",
    "B05006_057": "Total:!!Asia:!!South Central Asia:!!Afghanistan",
    "B05006_058": "Total:!!Asia:!!South Central Asia:!!Bangladesh",
    "B05006_059": "Total:!!Asia:!!South Central Asia:!!India",
    "B05006_060": "Total:!!Asia:!!South Central Asia:!!Iran",
    "B05006_061": "Total:!!Asia:!!South Central Asia:!!Kazakhstan",
    "B05006_062": "Total:!!Asia:!!South Central Asia:!!Nepal",
    "B05006_063": "Total:!!Asia:!!South Central Asia:!!Pakistan",
    "B05006_064": "Total:!!Asia:!!South Central Asia:!!Sri Lanka",
    "B05006_065": "Total:!!Asia:!!South Central Asia:!!Uzbekistan",
    "B05006_066": "Total:!!Asia:!!South Central Asia:!!Other South Central Asia",
    "B05006_067": "Total:!!Asia:!!South Eastern Asia:",
    "B05006_068": "Total:!!Asia:!!South Eastern Asia:!!Burma",
    "B05006_069": "Total:!!Asia:!!South Eastern Asia:!!Cambodia",
    "B05006_070": "Total:!!Asia:!!South Eastern Asia:!!Indonesia",
    "B05006_071": "Total:!!Asia:!!South Eastern Asia:!!Laos",
    "B05006_072": "Total:!!Asia:!!South Eastern Asia:!!Malaysia",
    "B05006_073": "Total:!!Asia:!!South Eastern Asia:!!Philippines",
    "B05006_074": "Total:!!Asia:!!South Eastern Asia:!!Singapore",
    "B05006_075": "Total:!!Asia:!!South Eastern Asia:!!Thailand",
    "B05006_076": "Total:!!Asia:!!South Eastern Asia:!!Vietnam",
    "B05006_077": "Total:!!Asia:!!South Eastern Asia:!!Other South Eastern Asia",
    "B05006_078": "Total:!!Asia:!!Western Asia:",
    "B05006_079": "Total:!!Asia:!!Western Asia:!!Armenia",
    "B05006_080": "Total:!!Asia:!!Western Asia:!!Iraq",
    "B05006_081": "Total:!!Asia:!!Western Asia:!!Israel",
    "B05006_082": "Total:!!Asia:!!Western Asia:!!Jordan",
    "B05006_083": "Total:!!Asia:!!Western Asia:!!Kuwait",
    "B05006_084": "Total:!!Asia:!!Western Asia:!!Lebanon",
    "B05006_085": "Total:!!Asia:!!Western Asia:!!Saudi Arabia",
    "B05006_086": "Total:!!Asia:!!Western Asia:!!Syria",
    "B05006_087": "Total:!!Asia:!!Western Asia:!!Turkey",
    "B05006_088": "Total:!!Asia:!!Western Asia:!!Yemen",
    "B05006_089": "Total:!!Asia:!!Western Asia:!!Other Western Asia",
    "B05006_090": "Total:!!Asia:!!Asia, n.e.c.",
    "B05006_091": "Total:!!Africa:",
    "B05006_092": "Total:!!Africa:!!Eastern Africa:",
    "B05006_093": "Total:!!Africa:!!Eastern Africa:!!Eritrea",
    "B05006_094": "Total:!!Africa:!!Eastern Africa:!!Ethiopia",
    "B05006_095": "Total:!!Africa:!!Eastern Africa:!!Kenya",
    "B05006_096": "Total:!!Africa:!!Eastern Africa:!!Somalia",
    "B05006_097": "Total:!!Africa:!!Eastern Africa:!!Uganda",
    "B05006_098": "Total:!!Africa:!!Eastern Africa:!!Zimbabwe",
    "B05006_099": "Total:!!Africa:!!Eastern Africa:!!Other Eastern Africa",
    "B05006_100": "Total:!!Africa:!!Middle Africa:",
    "B05006_101": "Total:!!Africa:!!Middle Africa:!!Cameroon",
    "B05006_102": "Total:!!Africa:!!Middle Africa:!!Congo",
    "B05006_103": (
        "Total:!!Africa:!!Middle Africa:!!Democratic Republic of Congo (Zaire)"
    ),
    "B05006_104": "Total:!!Africa:!!Middle Africa:!!Other Middle Africa",
    "B05006_105": "Total:!!Africa:!!Northern Africa:",
    "B05006_106": "Total:!!Africa:!!Northern Africa:!!Egypt",
    "B05006_107": "Total:!!Africa:!!Northern Africa:!!Morocco",
    "B05006_108": "Total:!!Africa:!!Northern Africa:!!Sudan",
    "B05006_109": "Total:!!Africa:!!Northern Africa:!!Other Northern Africa",
    "B05006_110": "Total:!!Africa:!!Southern Africa:",
    "B05006_111": "Total:!!Africa:!!Southern Africa:!!South Africa",
    "B05006_112": "Total:!!Africa:!!Southern Africa:!!Other Southern Africa",
    "B05006_113": "Total:!!Africa:!!Western Africa:",
    "B05006_114": "Total:!!Africa:!!Western Africa:!!Cabo Verde",
    "B05006_115": "Total:!!Africa:!!Western Africa:!!Ghana",
    "B05006_116": "Total:!!Africa:!!Western Africa:!!Liberia",
    "B05006_117": "Total:!!Africa:!!Western Africa:!!Nigeria",
    "B05006_118": "Total:!!Africa:!!Western Africa:!!Senegal",
    "B05006_119": "Total:!!Africa:!!Western Africa:!!Sierra Leone",
    "B05006_120": "Total:!!Africa:!!Western Africa:!!Other Western Africa",
    "B05006_121": "Total:!!Africa:!!Africa, n.e.c.",
    "B05006_122": "Total:!!Oceania:",
    "B05006_123": "Total:!!Oceania:!!Australia and New Zealand Subregion:",
    "B05006_124": "Total:!!Oceania:!!Australia and New Zealand Subregion:!!Australia",
    "B05006_125": (
        "Total:!!Oceania:!!Australia and New Zealand Subregion:!!"
        "Other Australian and New Zealand Subregion"
    ),
    "B05006_126": "Total:!!Oceania:!!Fiji",
    "B05006_127": "Total:!!Oceania:!!Micronesia",
    "B05006_128": "Total:!!Oceania:!!Oceania, n.e.c.",
    "B05006_129": "Total:!!Americas:",
    "B05006_130": "Total:!!Americas:!!Latin America:",
    "B05006_131": "Total:!!Americas:!!Latin America:!!Caribbean:",
    "B05006_132": "Total:!!Americas:!!Latin America:!!Caribbean:!!Bahamas",
    "B05006_133": "Total:!!Americas:!!Latin America:!!Caribbean:!!Barbados",
    "B05006_134": "Total:!!Americas:!!Latin America:!!Caribbean:!!Cuba",
    "B05006_135": "Total:!!Americas:!!Latin America:!!Caribbean:!!Dominica",
    "B05006_136": "Total:!!Americas:!!Latin America:!!Caribbean:!!Dominican Republic",
    "B05006_137": "Total:!!Americas:!!Latin America:!!Caribbean:!!Grenada",
    "B05006_138": "Total:!!Americas:!!Latin America:!!Caribbean:!!Haiti",
    "B05006_139": "Total:!!Americas:!!Latin America:!!Caribbean:!!Jamaica",
    "B05006_140": (
        "Total:!!Americas:!!Latin America:!!Caribbean:!!St. Vincent and the Grenadines"
    ),
    "B05006_141": "Total:!!Americas:!!Latin America:!!Caribbean:!!Trinidad and Tobago",
    "B05006_142": "Total:!!Americas:!!Latin America:!!Caribbean:!!West Indies",
    "B05006_143": "Total:!!Americas:!!Latin America:!!Caribbean:!!Other Caribbean",
    "B05006_144": "Total:!!Americas:!!Latin America:!!Central America:",
    "B05006_145": "Total:!!Americas:!!Latin America:!!Central America:!!Belize",
    "B05006_146": "Total:!!Americas:!!Latin America:!!Central America:!!Costa Rica",
    "B05006_147": "Total:!!Americas:!!Latin America:!!Central America:!!El Salvador",
    "B05006_148": "Total:!!Americas:!!Latin America:!!Central America:!!Guatemala",
    "B05006_149": "Total:!!Americas:!!Latin America:!!Central America:!!Honduras",
    "B05006_150": "Total:!!Americas:!!Latin America:!!Central America:!!Mexico",
    "B05006_151": "Total:!!Americas:!!Latin America:!!Central America:!!Nicaragua",
    "B05006_152": "Total:!!Americas:!!Latin America:!!Central America:!!Panama",
    "B05006_153": (
        "Total:!!Americas:!!Latin America:!!Central America:!!Other Central America"
    ),
    "B05006_154": "Total:!!Americas:!!Latin America:!!South America:",
    "B05006_155": "Total:!!Americas:!!Latin America:!!South America:!!Argentina",
    "B05006_156": "Total:!!Americas:!!Latin America:!!South America:!!Bolivia",
    "B05006_157": "Total:!!Americas:!!Latin America:!!South America:!!Brazil",
    "B05006_158": "Total:!!Americas:!!Latin America:!!South America:!!Chile",
    "B05006_159": "Total:!!Americas:!!Latin America:!!South America:!!Colombia",
    "B05006_160": "Total:!!Americas:!!Latin America:!!South America:!!Ecuador",
    "B05006_161": "Total:!!Americas:!!Latin America:!!South America:!!Guyana",
    "B05006_162": "Total:!!Americas:!!Latin America:!!South America:!!Peru",
    "B05006_163": "Total:!!Americas:!!Latin America:!!South America:!!Uruguay",
    "B05006_164": "Total:!!Americas:!!Latin America:!!South America:!!Venezuela",
    "B05006_165": (
        "Total:!!Americas:!!Latin America:!!South America:!!Other South America"
    ),
    "B05006_166": "Total:!!Americas:!!Northern America:",
    "B05006_167": "Total:!!Americas:!!Northern America:!!Canada",
    "B05006_168": "Total:!!Americas:!!Northern America:!!Other Northern America",
}
assert len(LABEL_BY_CELL_2020) == 168

# Era 2022-2024: 178 cells (ten added, Burma relabelled, ids renumbered
# from _059E on).
LABEL_BY_CELL_2022: dict[str, str] = {
    "B05006_001": "Total:",
    "B05006_002": "Total:!!Europe:",
    "B05006_003": "Total:!!Europe:!!Northern Europe:",
    "B05006_004": "Total:!!Europe:!!Northern Europe:!!Denmark",
    "B05006_005": "Total:!!Europe:!!Northern Europe:!!Ireland",
    "B05006_006": "Total:!!Europe:!!Northern Europe:!!Norway",
    "B05006_007": "Total:!!Europe:!!Northern Europe:!!Sweden",
    "B05006_008": (
        "Total:!!Europe:!!Northern Europe:!!United Kingdom (inc. Crown Dependencies):"
    ),
    "B05006_009": (
        "Total:!!Europe:!!Northern Europe:!!"
        "United Kingdom (inc. Crown Dependencies):!!"
        "United Kingdom, excluding England and Scotland"
    ),
    "B05006_010": (
        "Total:!!Europe:!!Northern Europe:!!"
        "United Kingdom (inc. Crown Dependencies):!!England"
    ),
    "B05006_011": (
        "Total:!!Europe:!!Northern Europe:!!"
        "United Kingdom (inc. Crown Dependencies):!!Scotland"
    ),
    "B05006_012": "Total:!!Europe:!!Northern Europe:!!Other Northern Europe",
    "B05006_013": "Total:!!Europe:!!Western Europe:",
    "B05006_014": "Total:!!Europe:!!Western Europe:!!Austria",
    "B05006_015": "Total:!!Europe:!!Western Europe:!!Belgium",
    "B05006_016": "Total:!!Europe:!!Western Europe:!!France",
    "B05006_017": "Total:!!Europe:!!Western Europe:!!Germany",
    "B05006_018": "Total:!!Europe:!!Western Europe:!!Netherlands",
    "B05006_019": "Total:!!Europe:!!Western Europe:!!Switzerland",
    "B05006_020": "Total:!!Europe:!!Western Europe:!!Other Western Europe",
    "B05006_021": "Total:!!Europe:!!Southern Europe:",
    "B05006_022": "Total:!!Europe:!!Southern Europe:!!Greece",
    "B05006_023": "Total:!!Europe:!!Southern Europe:!!Italy",
    "B05006_024": "Total:!!Europe:!!Southern Europe:!!Portugal",
    "B05006_025": "Total:!!Europe:!!Southern Europe:!!Portugal!!Azores Islands",
    "B05006_026": "Total:!!Europe:!!Southern Europe:!!Spain",
    "B05006_027": "Total:!!Europe:!!Southern Europe:!!Other Southern Europe",
    "B05006_028": "Total:!!Europe:!!Eastern Europe:",
    "B05006_029": "Total:!!Europe:!!Eastern Europe:!!Albania",
    "B05006_030": "Total:!!Europe:!!Eastern Europe:!!Belarus",
    "B05006_031": "Total:!!Europe:!!Eastern Europe:!!Bosnia and Herzegovina",
    "B05006_032": "Total:!!Europe:!!Eastern Europe:!!Bulgaria",
    "B05006_033": "Total:!!Europe:!!Eastern Europe:!!Croatia",
    "B05006_034": (
        "Total:!!Europe:!!Eastern Europe:!!"
        "Czechoslovakia (includes Czech Republic and Slovakia)"
    ),
    "B05006_035": "Total:!!Europe:!!Eastern Europe:!!Hungary",
    "B05006_036": "Total:!!Europe:!!Eastern Europe:!!Latvia",
    "B05006_037": "Total:!!Europe:!!Eastern Europe:!!Lithuania",
    "B05006_038": "Total:!!Europe:!!Eastern Europe:!!Moldova",
    "B05006_039": "Total:!!Europe:!!Eastern Europe:!!North Macedonia (Macedonia)",
    "B05006_040": "Total:!!Europe:!!Eastern Europe:!!Poland",
    "B05006_041": "Total:!!Europe:!!Eastern Europe:!!Romania",
    "B05006_042": "Total:!!Europe:!!Eastern Europe:!!Russia",
    "B05006_043": "Total:!!Europe:!!Eastern Europe:!!Serbia",
    "B05006_044": "Total:!!Europe:!!Eastern Europe:!!Ukraine",
    "B05006_045": "Total:!!Europe:!!Eastern Europe:!!Other Eastern Europe",
    "B05006_046": "Total:!!Europe:!!Europe, n.e.c.",
    "B05006_047": "Total:!!Asia:",
    "B05006_048": "Total:!!Asia:!!Eastern Asia:",
    "B05006_049": "Total:!!Asia:!!Eastern Asia:!!China:",
    "B05006_050": (
        "Total:!!Asia:!!Eastern Asia:!!China:!!China, excluding Hong Kong and Taiwan"
    ),
    "B05006_051": "Total:!!Asia:!!Eastern Asia:!!China:!!Hong Kong",
    "B05006_052": "Total:!!Asia:!!Eastern Asia:!!China:!!Taiwan",
    "B05006_053": "Total:!!Asia:!!Eastern Asia:!!Japan",
    "B05006_054": "Total:!!Asia:!!Eastern Asia:!!Korea",
    "B05006_055": "Total:!!Asia:!!Eastern Asia:!!Other Eastern Asia",
    "B05006_056": "Total:!!Asia:!!South Central Asia:",
    "B05006_057": "Total:!!Asia:!!South Central Asia:!!Afghanistan",
    "B05006_058": "Total:!!Asia:!!South Central Asia:!!Bangladesh",
    "B05006_059": "Total:!!Asia:!!South Central Asia:!!Bhutan",
    "B05006_060": "Total:!!Asia:!!South Central Asia:!!India",
    "B05006_061": "Total:!!Asia:!!South Central Asia:!!Iran",
    "B05006_062": "Total:!!Asia:!!South Central Asia:!!Kazakhstan",
    "B05006_063": "Total:!!Asia:!!South Central Asia:!!Nepal",
    "B05006_064": "Total:!!Asia:!!South Central Asia:!!Pakistan",
    "B05006_065": "Total:!!Asia:!!South Central Asia:!!Sri Lanka",
    "B05006_066": "Total:!!Asia:!!South Central Asia:!!Uzbekistan",
    "B05006_067": "Total:!!Asia:!!South Central Asia:!!Other South Central Asia",
    "B05006_068": "Total:!!Asia:!!South Eastern Asia:",
    "B05006_069": "Total:!!Asia:!!South Eastern Asia:!!Burma (Myanmar)",
    "B05006_070": "Total:!!Asia:!!South Eastern Asia:!!Cambodia",
    "B05006_071": "Total:!!Asia:!!South Eastern Asia:!!Indonesia",
    "B05006_072": "Total:!!Asia:!!South Eastern Asia:!!Laos",
    "B05006_073": "Total:!!Asia:!!South Eastern Asia:!!Malaysia",
    "B05006_074": "Total:!!Asia:!!South Eastern Asia:!!Philippines",
    "B05006_075": "Total:!!Asia:!!South Eastern Asia:!!Singapore",
    "B05006_076": "Total:!!Asia:!!South Eastern Asia:!!Thailand",
    "B05006_077": "Total:!!Asia:!!South Eastern Asia:!!Vietnam",
    "B05006_078": "Total:!!Asia:!!South Eastern Asia:!!Other South Eastern Asia",
    "B05006_079": "Total:!!Asia:!!Western Asia:",
    "B05006_080": "Total:!!Asia:!!Western Asia:!!Armenia",
    "B05006_081": "Total:!!Asia:!!Western Asia:!!Azerbaijan",
    "B05006_082": "Total:!!Asia:!!Western Asia:!!Georgia",
    "B05006_083": "Total:!!Asia:!!Western Asia:!!Iraq",
    "B05006_084": "Total:!!Asia:!!Western Asia:!!Israel",
    "B05006_085": "Total:!!Asia:!!Western Asia:!!Jordan",
    "B05006_086": "Total:!!Asia:!!Western Asia:!!Kuwait",
    "B05006_087": "Total:!!Asia:!!Western Asia:!!Lebanon",
    "B05006_088": "Total:!!Asia:!!Western Asia:!!Saudi Arabia",
    "B05006_089": "Total:!!Asia:!!Western Asia:!!Syria",
    "B05006_090": "Total:!!Asia:!!Western Asia:!!Turkey",
    "B05006_091": "Total:!!Asia:!!Western Asia:!!United Arab Emirates",
    "B05006_092": "Total:!!Asia:!!Western Asia:!!Yemen",
    "B05006_093": "Total:!!Asia:!!Western Asia:!!Other Western Asia",
    "B05006_094": "Total:!!Asia:!!Asia, n.e.c.",
    "B05006_095": "Total:!!Africa:",
    "B05006_096": "Total:!!Africa:!!Eastern Africa:",
    "B05006_097": "Total:!!Africa:!!Eastern Africa:!!Eritrea",
    "B05006_098": "Total:!!Africa:!!Eastern Africa:!!Ethiopia",
    "B05006_099": "Total:!!Africa:!!Eastern Africa:!!Kenya",
    "B05006_100": "Total:!!Africa:!!Eastern Africa:!!Somalia",
    "B05006_101": "Total:!!Africa:!!Eastern Africa:!!Tanzania",
    "B05006_102": "Total:!!Africa:!!Eastern Africa:!!Uganda",
    "B05006_103": "Total:!!Africa:!!Eastern Africa:!!Zimbabwe",
    "B05006_104": "Total:!!Africa:!!Eastern Africa:!!Other Eastern Africa",
    "B05006_105": "Total:!!Africa:!!Middle Africa:",
    "B05006_106": "Total:!!Africa:!!Middle Africa:!!Cameroon",
    "B05006_107": "Total:!!Africa:!!Middle Africa:!!Congo",
    "B05006_108": (
        "Total:!!Africa:!!Middle Africa:!!Democratic Republic of Congo (Zaire)"
    ),
    "B05006_109": "Total:!!Africa:!!Middle Africa:!!Other Middle Africa",
    "B05006_110": "Total:!!Africa:!!Northern Africa:",
    "B05006_111": "Total:!!Africa:!!Northern Africa:!!Algeria",
    "B05006_112": "Total:!!Africa:!!Northern Africa:!!Egypt",
    "B05006_113": "Total:!!Africa:!!Northern Africa:!!Morocco",
    "B05006_114": "Total:!!Africa:!!Northern Africa:!!Sudan",
    "B05006_115": "Total:!!Africa:!!Northern Africa:!!Other Northern Africa",
    "B05006_116": "Total:!!Africa:!!Southern Africa:",
    "B05006_117": "Total:!!Africa:!!Southern Africa:!!South Africa",
    "B05006_118": "Total:!!Africa:!!Southern Africa:!!Other Southern Africa",
    "B05006_119": "Total:!!Africa:!!Western Africa:",
    "B05006_120": "Total:!!Africa:!!Western Africa:!!Cabo Verde",
    "B05006_121": "Total:!!Africa:!!Western Africa:!!Ghana",
    "B05006_122": "Total:!!Africa:!!Western Africa:!!Ivory Coast",
    "B05006_123": "Total:!!Africa:!!Western Africa:!!Liberia",
    "B05006_124": "Total:!!Africa:!!Western Africa:!!Nigeria",
    "B05006_125": "Total:!!Africa:!!Western Africa:!!Senegal",
    "B05006_126": "Total:!!Africa:!!Western Africa:!!Sierra Leone",
    "B05006_127": "Total:!!Africa:!!Western Africa:!!Togo",
    "B05006_128": "Total:!!Africa:!!Western Africa:!!Other Western Africa",
    "B05006_129": "Total:!!Africa:!!Africa, n.e.c.",
    "B05006_130": "Total:!!Oceania:",
    "B05006_131": "Total:!!Oceania:!!Australia and New Zealand Subregion:",
    "B05006_132": "Total:!!Oceania:!!Australia and New Zealand Subregion:!!Australia",
    "B05006_133": (
        "Total:!!Oceania:!!Australia and New Zealand Subregion:!!"
        "Other Australian and New Zealand Subregion"
    ),
    "B05006_134": "Total:!!Oceania:!!Fiji",
    "B05006_135": "Total:!!Oceania:!!Marshall Islands",
    "B05006_136": "Total:!!Oceania:!!Micronesia",
    "B05006_137": "Total:!!Oceania:!!Oceania, n.e.c.",
    "B05006_138": "Total:!!Americas:",
    "B05006_139": "Total:!!Americas:!!Latin America:",
    "B05006_140": "Total:!!Americas:!!Latin America:!!Caribbean:",
    "B05006_141": "Total:!!Americas:!!Latin America:!!Caribbean:!!Bahamas",
    "B05006_142": "Total:!!Americas:!!Latin America:!!Caribbean:!!Barbados",
    "B05006_143": "Total:!!Americas:!!Latin America:!!Caribbean:!!Cuba",
    "B05006_144": "Total:!!Americas:!!Latin America:!!Caribbean:!!Dominica",
    "B05006_145": "Total:!!Americas:!!Latin America:!!Caribbean:!!Dominican Republic",
    "B05006_146": "Total:!!Americas:!!Latin America:!!Caribbean:!!Grenada",
    "B05006_147": "Total:!!Americas:!!Latin America:!!Caribbean:!!Haiti",
    "B05006_148": "Total:!!Americas:!!Latin America:!!Caribbean:!!Jamaica",
    "B05006_149": "Total:!!Americas:!!Latin America:!!Caribbean:!!St. Lucia",
    "B05006_150": (
        "Total:!!Americas:!!Latin America:!!Caribbean:!!St. Vincent and the Grenadines"
    ),
    "B05006_151": "Total:!!Americas:!!Latin America:!!Caribbean:!!Trinidad and Tobago",
    "B05006_152": "Total:!!Americas:!!Latin America:!!Caribbean:!!West Indies",
    "B05006_153": "Total:!!Americas:!!Latin America:!!Caribbean:!!Other Caribbean",
    "B05006_154": "Total:!!Americas:!!Latin America:!!Central America:",
    "B05006_155": "Total:!!Americas:!!Latin America:!!Central America:!!Belize",
    "B05006_156": "Total:!!Americas:!!Latin America:!!Central America:!!Costa Rica",
    "B05006_157": "Total:!!Americas:!!Latin America:!!Central America:!!El Salvador",
    "B05006_158": "Total:!!Americas:!!Latin America:!!Central America:!!Guatemala",
    "B05006_159": "Total:!!Americas:!!Latin America:!!Central America:!!Honduras",
    "B05006_160": "Total:!!Americas:!!Latin America:!!Central America:!!Mexico",
    "B05006_161": "Total:!!Americas:!!Latin America:!!Central America:!!Nicaragua",
    "B05006_162": "Total:!!Americas:!!Latin America:!!Central America:!!Panama",
    "B05006_163": (
        "Total:!!Americas:!!Latin America:!!Central America:!!Other Central America"
    ),
    "B05006_164": "Total:!!Americas:!!Latin America:!!South America:",
    "B05006_165": "Total:!!Americas:!!Latin America:!!South America:!!Argentina",
    "B05006_166": "Total:!!Americas:!!Latin America:!!South America:!!Bolivia",
    "B05006_167": "Total:!!Americas:!!Latin America:!!South America:!!Brazil",
    "B05006_168": "Total:!!Americas:!!Latin America:!!South America:!!Chile",
    "B05006_169": "Total:!!Americas:!!Latin America:!!South America:!!Colombia",
    "B05006_170": "Total:!!Americas:!!Latin America:!!South America:!!Ecuador",
    "B05006_171": "Total:!!Americas:!!Latin America:!!South America:!!Guyana",
    "B05006_172": "Total:!!Americas:!!Latin America:!!South America:!!Peru",
    "B05006_173": "Total:!!Americas:!!Latin America:!!South America:!!Uruguay",
    "B05006_174": "Total:!!Americas:!!Latin America:!!South America:!!Venezuela",
    "B05006_175": (
        "Total:!!Americas:!!Latin America:!!South America:!!Other South America"
    ),
    "B05006_176": "Total:!!Americas:!!Northern America:",
    "B05006_177": "Total:!!Americas:!!Northern America:!!Canada",
    "B05006_178": "Total:!!Americas:!!Northern America:!!Other Northern America",
}
assert len(LABEL_BY_CELL_2022) == 178

ERA_BY_VINTAGE: dict[int, dict[str, str]] = {
    2020: LABEL_BY_CELL_2020,
    2021: LABEL_BY_CELL_2020,
    2022: LABEL_BY_CELL_2022,
    2023: LABEL_BY_CELL_2022,
    2024: LABEL_BY_CELL_2022,
}
assert set(ERA_BY_VINTAGE) == set(VINTAGES)


def variables_for(vintage: int) -> tuple[str, ...]:
    """Estimate + MOE pair per pinned cell of the vintage's era."""
    return tuple(
        f"{cell}{suffix}" for cell in ERA_BY_VINTAGE[vintage] for suffix in ("E", "M")
    )


def _normalize(label: str) -> str:
    """Hyphen-insensitive label compare: the Census re-spelled "Foreign born"
    / "foreign born" as "Foreign-born" / "foreign-born" between vintages
    without changing any cell."""
    return label.replace("Foreign born", "Foreign-born").replace(
        "foreign born", "foreign-born"
    )


def verify_pinned_labels(vintage: int, cells: dict[str, str]) -> None:
    """Refuse to download if the live group metadata contradicts the pins.

    The pinned lists are never discovered at runtime, but the Census does
    renumber cells between vintages (B05006 did in 2022), so every run
    checks each pinned id's label against ``groups/{TABLE}.json`` (a
    key-free metadata endpoint) and hard-fails on any mismatch, naming the
    offending cells. Pass ``--skip-label-check`` to bypass when the metadata
    endpoint is down.
    """
    url = GROUPS_URL.format(vintage=vintage)
    live = json.loads(_api.http_get_bytes(url))["variables"]
    mismatches = []
    for cell, label in cells.items():
        got = live.get(f"{cell}E", {}).get("label", "<missing>")
        if _normalize(got) != _normalize(f"Estimate!!{label}"):
            mismatches.append(f"{cell}E: pinned {label!r}, live {got!r}")
    if mismatches:
        raise _api.CensusAPIError(
            f"{TABLE} {vintage}: {len(mismatches)} pinned cell(s) do not match "
            "the live group metadata - re-pin per vintage before downloading:\n  "
            + "\n  ".join(mismatches)
        )
    logger.info(f"{TABLE} {vintage}: {len(cells)} pinned cell labels verified")


def download(
    levels: list[str], *, force: bool = False, check_labels: bool = True
) -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    batch_counts: set[int] = set()
    for vintage in VINTAGES:
        cells = ERA_BY_VINTAGE[vintage]
        if check_labels:
            verify_pinned_labels(vintage, cells)
        batches = _api.chunk_variables(list(variables_for(vintage)))
        batch_counts.add(len(batches))
        dataset = f"{vintage}/acs/acs5"
        for level in levels:
            for_clause, in_clauses = _api.LEVEL_GEOGRAPHY[level]
            for i, batch in enumerate(batches, start=1):
                get_vars = ("NAME", *batch)
                _api.download_json_if_missing(
                    BRONZE_DIR / bronze_file_name(vintage, level, batch=i),
                    lambda d=dataset, g=get_vars, f=for_clause, i_=in_clauses: (
                        _api.fetch(d, g, f, i_)
                    ),
                    force=force,
                )

    _api.write_provenance(
        BRONZE_DIR,
        title="census/acs/foreign_born_by_country_of_birth",
        script="src/etl/census/acs/foreign_born_by_country_of_birth/download.py",
        sources=[
            (
                "acs5_{2020,2021}_{level}_b{1..7}.json",
                "ACS 5-year detailed table B05006 (Place of Birth for the "
                "Foreign-Born Population in the United States): all 168 "
                "estimate cells + MOE siblings of the 2020-2021 era, at state / "
                "county / unified school district / tract geography, 7 request "
                "batches per (vintage, level)",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
            (
                "acs5_{2022,2023,2024}_{level}_b{1..8}.json",
                "Same table, 2022-2024 era: all 178 estimate cells + MOE "
                "siblings (ten countries added, cells renumbered from _059E), "
                "8 request batches per (vintage, level)",
                f"{_api.API_ROOT}/{{vintage}}/acs/acs5",
            ),
        ],
        notes=[
            "Cell ids are NOT stable across vintages: LABEL_BY_CELL_2020 and "
            "LABEL_BY_CELL_2022 (download.py) pin the id -> label map per era; "
            "a transform must join eras on the label, never on the id.",
            "Every batch repeats NAME and the geography columns; the batch "
            "boundary falls at different cells in the two eras because the "
            "variable list is longer from 2022.",
        ],
    )
    logger.info(f"Bronze written to {BRONZE_DIR}")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--levels",
        default="states,counties,districts,tracts",
        help="comma-separated gold level names to pull",
    )
    parser.add_argument(
        "--force", action="store_true", help="re-download files that already exist"
    )
    parser.add_argument(
        "--skip-label-check",
        action="store_true",
        help="do not verify pinned labels against the live group metadata first",
    )
    args = parser.parse_args()
    levels = [lv.strip() for lv in args.levels.split(",") if lv.strip()]
    unknown = [lv for lv in levels if lv not in _api.LEVEL_GEOGRAPHY]
    if unknown:
        raise SystemExit(
            f"unknown or unsupported level(s) {unknown}; "
            f"valid: {list(_api.LEVEL_GEOGRAPHY)}"
        )
    download(levels, force=args.force, check_labels=not args.skip_label_check)


if __name__ == "__main__":
    main()

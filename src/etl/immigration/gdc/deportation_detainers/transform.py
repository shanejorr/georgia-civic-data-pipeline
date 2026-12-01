"""Transform the GDC "Detainers for Deportation" monthly report into gold.

Source: the Georgia Department of Corrections' **"O.C.G.A. 42-1-11.4 Monthly
Report - Detainers for Deportation"**, a Tableau dashboard exported to a
five-page PDF that GDC overwrites at one URL every month. It counts the
inmates in GDC custody who hold an active immigration (deportation) detainer
on the report's "Data as of" date, with the Grand Total broken down two ways:
by country of citizenship (pages 1-2) and by offense (pages 3-5). Six monthly
releases are held (as of 2025-03-31, 2025-04-30, 2025-08-29, 2025-12-31,
2026-08-31 and 2026-10-31): four Wayback Machine captures plus two live
downloads. Every month in between is gone - GDC keeps no archive, and the
September 2026 report was overwritten before it was downloaded - so the
series is sparse for good.

Measure family (data-cleaning-standards §2a): ONE. The event is an inmate in
GDC custody with an active detainer on the as-of date (a stock). The country
rows and the offense rows are the same headcount cut two ways; the key metric
`num_inmates_with_detainer` (unit count - the topic IS the headcount) carries
the Grand Total on the `all`/`all` row and the breakdowns on the others.

Gold shape (topic guidance, Shane 2026-09-23):

- **state rows only** - `county_fips` NULL on every row; no county file. The
  report is statewide and has no facility or county field.
- `year` + `month` from the as-of date (calendar, not fiscal; `month` from the
  as-of MONTH, not its day - August 2025 is dated Friday the 29th). There is
  **no `all` month**: a stock cannot be summed across months, and
  month-over-month change is net change, not new detainers.
- Per month: the `all`/`all` Grand Total row, one row per `citizenship_country`
  value with `offense_group = 'all'`, and one row per `offense_group` value with
  `citizenship_country = 'all'`. The source never crosses the two breakdowns,
  so no row pins both (a partial cross - see limitations).
- Both breakdowns are zero-filled over their full vocabularies. Tableau lists
  only non-empty rows, and the country rows reconcile to the Grand Total
  exactly in every month, so an absent country is a real zero (a state zero is
  real, `src/etl/immigration/CLAUDE.md`).

Key decisions (each also recorded on the manifest):

- **Extraction** (bronze-data-structure.md, "Extraction test"): pdfplumber
  word extraction with `use_text_flow=True` (`pdftotext -layout` emits one
  letter per line); the title band (`top < 95`) is skipped on every page - it
  is drawn over rows already labelled at the foot of the previous page - and
  the row labelled on both sides of a page boundary is de-duplicated by
  normalized key. Two guards make any layout change fail loudly instead of
  losing rows: every page's column header must name the table the page
  position implies, and each table's FULL value column (Tableau emits it on
  the table's first page, off-page rows included) must equal the Grand Total
  followed by the extracted rows' values in order. That is the read-loss
  accounting for a PDF: raw rows = the value column, parsed rows = labelled
  rows extracted.
- **Labels join months on a normalized key** (upper case, accents folded,
  every non-alphanumeric removed), never the raw string: the Tableau text
  layer changes with the export version and 54 keys have more than one
  spelling across the six files (`M URDER`, `RW ANDA`, `GrandTotal`,
  `crmnltrespassing`, ...). Each key resolves to a canonical GDC label through
  the explicit vocabularies below (`COUNTRY_LABELS`, `OFFENSE_GROUPS`); an
  unseen key stops the transform. `KNOWN_SPELLING_VARIANTS` pins the residual
  oddities the structure doc names, and every observed variant spelling is
  recorded on the manifest (`label_spellings`).
- **`citizenship_country`** uses the sub_topic's shared vocabulary
  (`_shared.citizenship_key_expr`: 22 countries + `other` + `unknown`) after
  two topic-local aliases (`COUNTRY_ALIASES`): GDC's `Null` row (inmates with
  no recorded citizenship, from December 2025) -> `unknown`, and GDC's ISO
  long form `RUSSIAN FEDERATION` -> the shared `RUSSIA`. `KOREA, REPUBLIC OF`
  is already a shared spelling; no other GDC label names one of the 22 under a
  different form. The effective per-label map is recorded so `other` is
  auditable. Country rows partition the total (one citizenship per inmate), so
  collapsing labels into `other` sums exactly.
- **`offense_group`** collapses GDC's 134 offense codes (25-character code
  text such as `BURG 1ST AFT 6/30/12`) into seven groups modelled on the six
  broad crime categories GDC itself uses in its monthly Inmate Statistical
  Profile (Violent, Sex Crime, Property, Drug, Habit/DUI, Other), with Drug
  split into trafficking and other drug offenses. 128 of the first 130 labels
  are GDC offense-code names that appear verbatim in GDC's December 2025
  all-inmates profile (GDC, *Inmate Statistical Profile, All Active Inmates*,
  produced 01-JAN-26, not bronze -
  https://gdc.georgia.gov/document/monthly-statistical-reports/profile-all-inmates-2025-12/download),
  and the four first listed in October 2026, plus `CRMNL TRESPASSING`, appear
  verbatim in the October 2026 edition of the same profile (produced
  01-NOV-26, not bronze -
  https://gdc.georgia.gov/document/monthly-statistical-reports/profileallinmates202610/download)
  (code numbers in the comments below); GDC does not publish its
  code-to-category table, so the per-code assignment is this platform's. It
  is anchored on GDC's code series and checked against GDC's published
  category totals: applied to the December 2025 veterans profile (2,079
  inmates, every primary-offense code listed; GDC, *Inmate Statistical
  Profile, Inmate Validated Veterans*, produced 01-JAN-26, not bronze -
  https://gdc.georgia.gov/document/monthly-statistical-reports/profile-all-veterans-2025-12/download)
  the scheme reproduces GDC's six category totals to within one
  inmate, and that check is what places the non-obvious codes -
  POSS OF FIREARM DUR CRIME and CRUELTY TO CHILDREN in violent, COMPUTER
  PORNOGRAPHY in sex_offense (and TRAFFICK SEXUAL SERVITUDE not in it),
  HIT-RUN W/INJURY/FATALITY in traffic_dui, RACKETEERING in property. The full
  code -> group map is recorded on the manifest.
- **An offense-group count is inmate-offense pairs, not inmates.** The report
  counts an inmate serving for two offenses under both, so the offense rows
  sum 2.7-3.1% above the Grand Total (51-59 inmates a month; verified on the
  full value column, not an extraction artefact). Summing codes into a group
  keeps that overlap and can add more (an inmate holding two codes in the same
  group counts twice in it), so a group value is an upper bound on the
  distinct inmates in it. The total is never derived from the offense rows and
  the contract says not to compute offense shares against their sum.
- **Dedup tie-break**: none is needed - every (year, month, breakdown value)
  cell is built once by aggregation, and a month's file is asserted unique.
  `deduplicate_by_levels(..., sort_col="num_inmates_with_detainer")` runs as a
  safety net after `assert_no_natural_key_collisions`; it can only ever see
  identical rows.
- **§4b**: no masks. Every value is a non-negative integer count, the country
  rows reconcile exactly, and the offense overcount is the source's documented
  semantics, not a defect.
- **No suppression**: GDC publishes every cell, single-inmate rows included.
  The topic is a published government aggregate and is listed in
  `IMMIGRATION_DOMAIN_CONFIG["disclosure_control"]["exempt_topics"]`.

Quality checks authored (§15b): the country breakdown reconciles to the total
exactly; the offense breakdown is at least the total and at most 10% above it
(a fixed ceiling - the measured overcount is 2.7-3.1%); every month carries the
total row and the complete zero-filled grid; no row crosses the breakdowns;
`county_fips` is always NULL; counts are never NULL.

Usage:
    uv run python -m src.etl.immigration.gdc.deportation_detainers.transform
"""

from __future__ import annotations

import logging
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import pdfplumber
import polars as pl

from src.etl.immigration.deportation_data._shared import (
    ALL,
    CITIZENSHIP_COUNTRIES,
    CITIZENSHIP_UNKNOWN_LABELS,
    CITIZENSHIP_VALUES,
    MONTHS,
    citizenship_key_expr,
)
from src.utils.metadata import write_data_dictionary
from src.utils.readers import list_bronze_files
from src.utils.transformers import (
    IMMIGRATION_DETAIL_LEVEL_FILES,
    TransformManifest,
    assert_no_natural_key_collisions,
    deduplicate_by_levels,
    export_to_parquet,
    harmonize_columns,
    null_aggregate_geography,
    validate_output,
)
from src.utils.validators import (
    IMMIGRATION_DOMAIN_CONFIG,
    check_null_rate_spikes,
    run_topic_validation,
)

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "deportation_detainers"
BRONZE_DIR = Path("data/bronze/immigration/gdc/deportation_detainers")
GOLD_DIR = Path("data/gold/immigration/deportation_detainers")
SOURCE_URL = "https://gdc.georgia.gov/organization/about-gdc/research-and-reports"

# The downloader names each file after the report's own as-of date; the date
# is also read from page 1 and the two must agree.
FILE_DATE_RE = re.compile(r"^gdc_deportation_detainers_(\d{4})-(\d{2})-(\d{2})\.pdf$")
# "Data as of: 8/31/2026 5:03:14 AM". Tableau 2025 exports drop the spaces
# ("Dataasof:12/31/20255:55:30AM"), so whitespace is optional throughout. The
# time is early-morning Eastern and is not used: the date is taken as printed.
AS_OF_RE = re.compile(r"Data\s*as\s*of:?\s*(\d{1,2})/(\d{1,2})/(\d{4})")

# --- Page geometry (points; every file is five letter pages, 612 x 792) -----
# `use_text_flow` is what the tagged 2025.1+ exports need (their glyph boxes
# overlap, so geometric splitting yields `GrandT otal`); it is harmless on the
# untagged exports, and the normalized key absorbs the intra-word gaps it adds.
WORD_OPTIONS = {"x_tolerance": 1.5, "y_tolerance": 2, "use_text_flow": True}
# The three-line title block plus the column header occupy `top < 95` on every
# page and are drawn over the first rows of each continuation window - rows
# already labelled at the foot of the previous page.
TITLE_BAND_BOTTOM = 95.0
# The column header ("Country of Citizenship" / "Offense") sits at top ~89-91;
# the footnote above it (top ~70) also says "Citizenship", so the header is
# read only from this zone.
HEADER_ZONE_TOP = 80.0
ROW_TOLERANCE = 3.0  # words within 3 pt of a line's first word share the line
VALUE_X_MIN = 380.0  # values are right-aligned ending at x ~415 / ~440
VALUE_RE = re.compile(r"^[\d,]+$")

COUNTRY = "country"
OFFENSE = "offense"
# Page 1-2: country table; pages 3-5: offense table (all six files).
PAGE_TABLES: tuple[str, ...] = (COUNTRY, COUNTRY, OFFENSE, OFFENSE, OFFENSE)
# Normalized token that identifies each table's column header.
HEADER_TOKENS: dict[str, str] = {COUNTRY: "CITIZENSHIP", OFFENSE: "OFFENSE"}
GRAND_TOTAL_KEY = "GRANDTOTAL"

# The offense rows overlap (ETL consideration 3). The measured overcount is
# 2.7-3.1%; this FIXED reviewed ceiling is the contract bound that catches an
# extraction regression (e.g. boundary rows counted twice) long before it could
# ship. Raising it is a review decision.
MAX_OFFENSE_OVERCOUNT = 0.10


def normalize_key(label: str) -> str:
    """Join key for a printed label: accents folded, upper case, A-Z0-9 only.

    Every spelling the Tableau text layer produces for one label (`M URDER`,
    `RW ANDA`, `CONGO,DEMOCRATIC REPUBLIC OF THE`, `crmnltrespassing`) differs
    only in spacing, punctuation or case, so all collapse to one key.
    """
    folded = unicodedata.normalize("NFKD", label)
    folded = "".join(c for c in folded if not unicodedata.combining(c))
    return re.sub(r"[^A-Z0-9]", "", folded.upper())


# =============================================================================
# 2. Vocabularies
# =============================================================================

# Every country-of-citizenship label seen across the six releases, in GDC's
# canonical spelling (bronze-data-structure.md, "Categorical columns"). A new
# label stops the transform: add it here, and first check whether it names one
# of the 22 shared countries under a different form (then alias it below).
COUNTRY_LABELS: tuple[str, ...] = (
    "ALBANIA",
    "ANTIGUA AND BARBUDA",
    "ARGENTINA",
    "BAHAMAS",
    "BARBADOS",
    "BELARUS",
    "BELIZE",
    "BENIN",
    "BHUTAN",
    "BOSNIA AND HERZEGOVINA",
    "BRAZIL",
    "CAMBODIA",
    "CAMEROON",
    "CANADA",
    "CENTRAL AFRICAN REPUBLIC",
    "CHAD",
    "CHILE",
    "CHINA",
    "COLOMBIA",
    "CONGO",
    "CONGO, DEMOCRATIC REPUBLIC OF THE",
    "COSTA RICA",
    "CUBA",
    "CZECH REPUBLIC",
    "CÔTE D'IVOIRE",
    "DOMINICA",
    "DOMINICAN REPUBLIC",
    "ECUADOR",
    "EGYPT",
    "EL SALVADOR",
    "EQUATORIAL GUINEA",
    "ERITREA",
    "ESTONIA",
    "ETHIOPIA",
    "GAMBIA",
    "GERMANY",
    "GHANA",
    "GRENADA",
    "GUATEMALA",
    "GUYANA",
    "HAITI",
    "HONDURAS",
    "INDIA",
    "INDONESIA",
    "IRAQ",
    "ISRAEL",
    "ITALY",
    "JAMAICA",
    "JAPAN",
    "KAZAKHSTAN",
    "KENYA",
    "KOREA, REPUBLIC OF",
    "LAO PEOPLE'S DEMOCRATIC REPUBLIC",
    "LEBANON",
    "LIBERIA",
    "MALI",
    "MEXICO",
    "MICRONESIA, FEDERATED STATES OF",
    "MOLDOVA, REPUBLIC OF",
    "MYANMAR",
    "NEPAL",
    "NETHERLANDS",
    "NICARAGUA",
    "NIGERIA",
    "Null",
    "PAKISTAN",
    "PANAMA",
    "PARAGUAY",
    "PERU",
    "PHILIPPINES",
    "ROMANIA",
    "RUSSIAN FEDERATION",
    "RWANDA",
    "SAINT LUCIA",
    "SAINT VINCENT AND GRENADINES",
    "SENEGAL",
    "SIERRA LEONE",
    "SOMALIA",
    "SOUTH AFRICA",
    "SPAIN",
    "SUDAN",
    "THAILAND",
    "TOGO",
    "TRINIDAD AND TOBAGO",
    "TURKEY",
    "UGANDA",
    "UKRAINE",
    "UNITED KINGDOM",
    "URUGUAY",
    "VENEZUELA",
    "VIETNAM",
    "VIRGIN ISLANDS, BRITISH",
    "ZAMBIA",
    "ZIMBABWE",
)

# Topic-local aliases applied BEFORE the shared citizenship expression (never
# edit `_shared.py` for one source's spelling). `Null` is GDC's row for inmates
# with no recorded citizenship - a real count, not suppression - and the shared
# vocabulary's `unknown`; `RUSSIAN FEDERATION` is GDC's ISO long form of the
# shared `RUSSIA`. `KOREA, REPUBLIC OF` needs no alias (already shared).
COUNTRY_ALIASES: dict[str, str] = {
    "Null": "UNKNOWN",
    "RUSSIAN FEDERATION": "RUSSIA",
}

# GDC's 134 offense codes, grouped. Modelled on the six broad crime categories
# of GDC's Inmate Statistical Profile, with Drug split in two; the numbers are
# GDC's own offense codes as GDC's all-inmates profile prints them. Two labels
# do not appear in the December 2025 profile: VIOL GA CNTRL SBST ACT carries no
# code, and CRMNL TRESPASSING, like the four first listed in October 2026 -
# 1316, 1712, 1713, 1807 - is numbered from the October 2026 profile (see the
# module docstring). Rules, in order:
#   1. GDC's code series: 11xx homicide / 13xx assault, kidnapping, threats /
#      19xx robbery -> violent; 20xx-21xx -> sex_offense; 14xx-18xx -> property;
#      40xx-41xx -> drug; 50xx -> traffic_dui; public-order, government,
#      weapons and miscellaneous series -> other.
#   2. Where GDC's published category totals show a code sits outside its
#      series, follow GDC (see the module docstring): 2910 and 2801 -> violent,
#      1760 -> sex_offense, 1331 not sex_offense, 3404 -> property.
#   3. drug_trafficking = the trafficking offenses of O.C.G.A. § 16-13-31: every
#      `TRAF ...` code, conspiracy to traffic, and manufacturing
#      methamphetamine, which § 16-13-31(f) defines as trafficking. Every other
#      controlled-substance code is drug_other.
#   4. The misc/new series (28xx, 70xx, 99xx) by the offense's nature.
OFFENSE_GROUPS: dict[str, tuple[str, ...]] = {
    "violent": (
        "ABUSE NEGLECT ELDER/DISAB",  # 2812 - abuse of a disabled/elder person
        "AGGRAV ASSAULT",  # 1302
        "AGGRAV ASSAULT PEACE OFCR",  # 1314
        "AGGRAV BATTERY",  # 1305
        "AGGRAV BATTERY PEACE OFCR",  # 1315
        "AGGRAV STALKING",  # 1321
        "ARMED ROBBERY",  # 1902
        "ATMPT ARMED ROBBERY",  # 1992
        "ATMPT KIDNAP",  # 1390
        "ATMPT MURDER",  # 1190
        "ATMPT ROBBERY",  # 1991
        "CRUELTY TO CHILDREN",  # 2801 - violent per GDC's category totals
        "EXPLOIT DISABLED/ELDER",  # 7022 - O.C.G.A. 16-5-102, crimes vs person
        "FALSE IMPRISONMENT",  # 1308
        "FAMILY VIOLENCE BATTERY",  # 1301
        "HIJACKING MOTOR VEHICLE",  # 1911
        "HOME INVASION 1ST DEGREE",  # 7007 - armed entry of an occupied home
        "HOM VEHICLE 2ND DEGREE",  # 7041 - as vehicular homicide (1123)
        "HOMICIDE BY VESSEL",  # 1124
        "INJURY BY VEHICLE",  # 1318
        "INTERFERENCE WITH CUSTODY",  # 1312
        "INVOLUNTARY MANSLAUGHTER",  # 1103
        "KIDNAPPING",  # 1311
        "MISC FAMILY VIOLENCE",  # 1306
        "MURDER",  # 1101
        "MURDER 2ND DEGREE",  # 9915
        "POSS FA BY C/F DUR CRIME",  # 9919 - as 2910 (firearm during a crime)
        "POSS OF FIREARM DUR CRIME",  # 2910 - violent per GDC's category totals
        "ROBBERY",  # 1901
        "ROBBERY BY FORCE",  # 1903
        "ROBBERY BY INTIMIDATION",  # 1904
        "ROBBERY BY SUDDEN SNATCH",  # 1905
        "SIMPLE BATTERY",  # 1316
        "TERRORIST THREATS & ACTS",  # 1307
        "TRAFFICK SEXUAL SERVITUDE",  # 1331 - 13xx; GDC's totals: not Sex Crime
        "VEHICULAR HOMICIDE",  # 1123
        "VOLUNTARY MANSLAUGHTER",  # 1102
    ),
    "sex_offense": (
        "AGG ASLT W INTNT TO RAPE",  # 2095
        "AGGRAV CHILD MOLESTATION",  # 2021
        "AGGRAV SEXUAL BATTERY",  # 2009
        "AGGRAV SODOMY",  # 2003
        "ATMPT RAPE",  # 2091
        "CHILD MOLESTATION",  # 2019
        "COMPUTER PORNOGRAPHY",  # 1760 - sex crime per GDC's category totals
        "ENTICING CHILD-INDEC PURP",  # 2020
        "INCEST",  # 2006
        "INCEST ATMPT",  # 2098
        "MISC OBSCENITY",  # 2100
        "MISC SEXUAL OFFENSE",  # 2000
        "RAPE",  # 2001
        "SEX EXPLOITATION CHILD",  # 2843
        "SEX OFFENDER FAIL REGISTR",  # 2026 - GDC counts it as a sex crime
        "SEXUAL BATTERY",  # 2011
        "SODOMY",  # 2002
        "STATUTORY RAPE",  # 2018
    ),
    "property": (
        "ARSON 1ST DEGREE",  # 1401 - O.C.G.A. ch. 7, offenses against property
        "ARSON 2ND DEGREE",  # 1402
        "ATMPT BURGLARY",  # 1690
        "BURG 1ST AFT 6/30/12",  # 1611 - burglary 1st degree, after 30 Jun 2012
        "BURG 2ND AFT 6/30/12",  # 1612
        "BURG BEF 7/1/12",  # 1601
        "BURGLARY SMASH AND GRAB",  # 7044
        "CRMNL DAMAGE 1ST DEGREE",  # 1501
        "CRMNL DAMAGE 2ND DEGREE",  # 1502
        "CRMNL TRESPASSING",  # 9912 - October 2026 profile; 99xx by nature
        "ENTERING VEHICLE",  # 1880
        "FORG 1ST AFT 6/30/12",  # 1711
        "FORG 1ST BEF 7/1/12",  # 1701
        "FORG 2ND AFT 6/30/12",  # 1712
        "FORG 3RD AFT 6/30/12",  # 1713
        "FRAUDULENT CREDIT CARD",  # 1753
        "IDENTITY FRAUD",  # 7048
        "POSS TOOLS COMMIT CRIME",  # 1602
        "RACKETEERING",  # 3404 - property per GDC's category totals
        "THEFT BRING PROP IN STATE",  # 1815
        "THEFT BY DECEPTION",  # 1803
        "THEFT BY REC STOLEN PROP",  # 1806
        "THEFT BY SHOPLIFTING",  # 1821
        "THEFT BY TAKING",  # 1802
        "THEFT CREDIT CARD",  # 1751
        "THEFT OF SERVICES",  # 1807
    ),
    "drug_trafficking": (
        "CNSPIRE TRAFFIC CNTRL SUB",  # 4130 - conspiracy to traffic
        "MANF METHAMPH UNSPEC AMT",  # 4147 - trafficking, O.C.G.A. 16-13-31(f)
        "TRAF AMPHTMINE 28-199 GM",  # 4126
        "TRAF AMPHTMINE 400+ GM",  # 4128
        "TRAF COCAINE 201-400 GM",  # 4102
        "TRAF COCAINE 401+ GM",  # 4103
        "TRAF COCAINE LESS 200 GM",  # 4101
        "TRAF FENTANYL 14-27 GRAM",  # 7068
        "TRAF FENTANYL 4-14 GRAM",  # 7067
        "TRAF MARIJNA 10-2000 LB",  # 4121
        "TRAF MDA/EXTSY 200-399GM",  # 4151
        "TRAF MDA/EXTSY 28-199GM",  # 4150
        "TRAF METHAMPH 200-399 GM",  # 4141
        "TRAF METHAMPH 28-199 GM",  # 4140
        "TRAF METHAMPH 400+ GM",  # 4142
        "TRAF METHAMPH UNSPEC AMT",  # 4146
        "TRAF NARCOTIC 15-28 GM",  # 4112
        "TRAF NARCOTIC 29+ GM",  # 4113
        "TRAF NARCOTIC LESS 14 GM",  # 4111
    ),
    "drug_other": (
        "ATT/CONSPRCY COMMT C/S/OF",  # 4134 - attempt/conspiracy, any C/S offense
        "MANUFACT METH NEAR CHILD",  # 2803 - meth manufacture near a child
        "POSS METHAMPHETAMINE",  # 4031
        "POSS OF COCAINE",  # 4022
        "POSS OF MARIJUANA",  # 4009
        "POSS SCHEDULE I DRUG",  # 7034
        "POSS SCHEDULE II DRUG",  # 9916
        "POSS W INT DIS OTHER DRUG",  # 4053
        "POSS W INT DIST COCAINE",  # 4050
        "POSS W INT DIST MARIJUANA",  # 4051
        "POSS W INT DIST METH",  # 4052
        "S/D COCAINE",  # 4021 - sale/distribution
        "S/D OF MARIJUANA",  # 4004
        "SALE METHAMPHETAMINE",  # 4032
        "VIOL DNGROUS DRGS ACT",  # 4013
        "VIOL GA CNTRL SBST ACT",  # (no code in the profile)
    ),
    "traffic_dui": (
        "DRVNG HABTL VIOLATOR",  # 5004
        "HABIT TRAF VIOL/IMPAIRED",  # 5005
        "HIT-RUN W/INJURY/FATALITY",  # 5007 - GDC's Habit/DUI per its totals
        "VIOL MOTOR VEHICLE LAWS",  # 5001
    ),
    "other": (
        "AGGRAV CRUELTY TO ANIMALS",  # 2972
        "CONCEAL DEATH OF ANOTHER",  # 1125 - obstruction (O.C.G.A. 16-10-31)
        "CONSPIRACY",  # 9901
        "CRML ATMPT FELONY",  # 7027 - criminal attempt, felony unspecified
        "CRMNL INTERFERE GOVT PROP",  # 2613
        "FALSE STATEMENTS GOVT",  # 2408
        "FLEEING/ELUDING POLICE",  # 2316
        "GANG PARTICIPATION",  # 9914
        "MUTINY IN PENAL INST",  # 2507
        "OBSTR OF LAW ENF OFFICER",  # 2314
        "PEEPING TOM",  # 3002 - invasion-of-privacy series
        "POSS FIREARM 1ST OFFENDER",  # 2913
        "POSS FIREARM CONVCT FELON",  # 2914
        "VIOLATN OTHR STATES LAW",  # 8001
    ),
}
OFFENSE_GROUP_MAP: dict[str, str] = {
    label: group for group, labels in OFFENSE_GROUPS.items() for label in labels
}
OFFENSE_GROUP_VALUES: list[str] = sorted(OFFENSE_GROUPS)

# Residual spellings the text layer produces that the normalized key must
# absorb (bronze-data-structure.md, ETL consideration 1). Checked in main():
# each must resolve to its canonical label, so a change to `normalize_key` that
# stopped covering them fails loudly.
KNOWN_SPELLING_VARIANTS: dict[str, str] = {
    "INTERFERENCE W ITH CUSTODY": "INTERFERENCE WITH CUSTODY",
    "MU TINY IN PENAL INST": "MUTINY IN PENAL INST",
    "crmnltrespassing": "CRMNL TRESPASSING",
    "M URDER": "MURDER",
    "ANTIGUAA NDB ARBUDA": "ANTIGUA AND BARBUDA",
    "RW ANDA": "RWANDA",
    "J A P A N": "JAPAN",
    "J A M A I C A": "JAMAICA",
    "GrandT otal": "Grand Total",
}


def _label_index(labels: list[str] | tuple[str, ...]) -> dict[str, str]:
    """Map normalized key -> canonical label, refusing two labels on one key."""
    index: dict[str, str] = {}
    for label in labels:
        key = normalize_key(label)
        if key in index:
            raise ValueError(f"Labels {index[key]!r} and {label!r} share key {key}")
        index[key] = label
    return index


COUNTRY_LABEL_BY_KEY = _label_index(COUNTRY_LABELS)
OFFENSE_LABEL_BY_KEY = _label_index(list(OFFENSE_GROUP_MAP))

# =============================================================================
# 3. Gold schema
# =============================================================================

STANDARD_COLUMNS = [
    "year",
    "month",
    "county_fips",
    "citizenship_country",
    "offense_group",
    "num_inmates_with_detainer",
    "detail_level",
]

TARGET_TYPES: dict[str, pl.DataType] = {
    "year": pl.Int32,
    "month": pl.Utf8,
    "county_fips": pl.Utf8,
    "citizenship_country": pl.Utf8,
    "offense_group": pl.Utf8,
    "num_inmates_with_detainer": pl.Int64,
    "detail_level": pl.Utf8,
}

KEY_METRIC = "num_inmates_with_detainer"
METRIC_COLUMNS = [KEY_METRIC]
NATURAL_KEYS = ["year", "month", "county_fips", "citizenship_country", "offense_group"]
# Rows per month: the total, the country grid, the offense-group grid.
ROWS_PER_MONTH = 1 + len(CITIZENSHIP_VALUES) + len(OFFENSE_GROUP_VALUES)

# =============================================================================
# 4. Extraction
# =============================================================================


@dataclass
class TableExtract:
    """One breakdown table of one report, as read from its pages."""

    name: str
    total: int | None = None
    # (normalized key, label as printed, value), in printed order.
    rows: list[tuple[str, str, int]] = field(default_factory=list)
    # The table's full value column (Grand Total first), from its first page.
    value_column: list[int] = field(default_factory=list)
    lines_read: int = 0
    boundary_duplicates: int = 0

    @property
    def row_sum(self) -> int:
        return sum(value for _, _, value in self.rows)


@dataclass
class ReportExtract:
    """Everything the transform uses from one monthly PDF."""

    path: Path
    as_of: date
    creator: str
    tables: dict[str, TableExtract]


def _is_value(word: dict) -> bool:
    return word["x0"] > VALUE_X_MIN and bool(VALUE_RE.match(word["text"]))


def _to_int(text: str) -> int:
    return int(text.replace(",", ""))


def _page_lines(words: list[dict], height: float) -> list[tuple[float, list[dict]]]:
    """Visible words on a page, clustered into lines by `top`, left to right.

    The value column is also emitted for rows outside the page window (top < 0
    or > the page height) while labels are not; only visible words form lines.
    """
    visible = [w for w in words if w["top"] >= 0 and w["bottom"] <= height]
    visible.sort(key=lambda w: (w["top"], w["x0"]))
    lines: list[tuple[float, list[dict]]] = []
    for word in visible:
        if lines and abs(word["top"] - lines[-1][0]) <= ROW_TOLERANCE:
            lines[-1][1].append(word)
        else:
            lines.append((word["top"], [word]))
    return [(top, sorted(ws, key=lambda w: w["x0"])) for top, ws in lines]


def _value_column(words: list[dict]) -> list[int]:
    """The table's full value column, off-page rows included, top to bottom."""
    values = sorted((w for w in words if _is_value(w)), key=lambda w: w["top"])
    return [_to_int(w["text"]) for w in values]


def _read_as_of(words: list[dict]) -> date:
    text = " ".join(w["text"] for w in words)
    match = AS_OF_RE.search(text)
    if match is None:
        raise ValueError("no 'Data as of' date on page 1")
    month, day, year = (int(g) for g in match.groups())
    return date(year, month, day)


def _check_header(
    lines: list[tuple[float, list[dict]]], expected: str, where: str
) -> None:
    """The page's column header must name the table its position implies."""
    zone = "".join(
        normalize_key(w["text"])
        for top, words in lines
        if HEADER_ZONE_TOP <= top < TITLE_BAND_BOTTOM
        for w in words
    )
    found = [name for name, token in HEADER_TOKENS.items() if token in zone]
    if found != [expected]:
        raise ValueError(
            f"{where}: expected the {expected!r} table header, found {found} "
            f"(header zone text {zone!r}) - the report layout changed"
        )


def _read_page(
    lines: list[tuple[float, list[dict]]],
    table: TableExtract,
    seen: dict[str, tuple[int, int]],
    page_no: int,
) -> None:
    """Add a page's labelled rows to its table, dropping page-boundary repeats.

    Rows in the title band are skipped (see TITLE_BAND_BOTTOM). A value with
    no label below the band belongs to a row labelled on the next page. A key
    seen earlier in the table is a boundary repeat only when it was on the
    previous page with the same value; anything else is an error.
    """
    where = f"page {page_no}"
    _check_header(lines, table.name, where)
    for top, words in lines:
        if top < TITLE_BAND_BOTTOM:
            continue
        label_words = [w for w in words if not _is_value(w)]
        values = [w for w in words if _is_value(w)]
        if not label_words:
            continue
        label = " ".join(w["text"] for w in label_words)
        if not values:
            raise ValueError(f"{where}: labelled row {label!r} has no value")
        key, value = normalize_key(label), _to_int(values[-1]["text"])
        table.lines_read += 1
        if key in seen:
            seen_page, seen_value = seen[key]
            if seen_page != page_no - 1 or seen_value != value:
                raise ValueError(
                    f"{where}: {label!r} = {value} repeats page {seen_page}'s "
                    f"value {seen_value} - not a page-boundary duplicate"
                )
            table.boundary_duplicates += 1
            continue
        seen[key] = (page_no, value)
        if key == GRAND_TOTAL_KEY:
            table.total = value
        else:
            table.rows.append((key, label, value))


def _verify_table(table: TableExtract, name: str) -> None:
    """Completeness: the extracted rows ARE the table's full value column."""
    if table.total is None:
        raise ValueError(f"{name}: no Grand Total in the {table.name} table")
    extracted = [table.total] + [value for _, _, value in table.rows]
    if extracted != table.value_column:
        first = next(
            (
                i
                for i, (a, b) in enumerate(
                    zip(extracted, table.value_column, strict=False)
                )
                if a != b
            ),
            min(len(extracted), len(table.value_column)),
        )
        raise ValueError(
            f"{name}: {table.name} table - {len(extracted)} extracted values vs "
            f"{len(table.value_column)} in the value column; first difference "
            f"at position {first}. A row was lost or mislabelled."
        )


def extract_report(path: Path) -> ReportExtract:
    """Read one monthly PDF into its two tables, verified complete."""
    match = FILE_DATE_RE.match(path.name)
    if match is None:
        raise ValueError(f"Unexpected bronze file name: {path.name}")
    file_date = date(*(int(g) for g in match.groups()))

    with pdfplumber.open(path) as pdf:
        if len(pdf.pages) != len(PAGE_TABLES):
            raise ValueError(
                f"{path.name}: {len(pdf.pages)} pages, expected {len(PAGE_TABLES)}"
            )
        creator = str((pdf.metadata or {}).get("Creator", ""))
        tables = {name: TableExtract(name) for name in (COUNTRY, OFFENSE)}
        seen: dict[str, dict[str, tuple[int, int]]] = {COUNTRY: {}, OFFENSE: {}}
        for page_no, (page, name) in enumerate(
            zip(pdf.pages, PAGE_TABLES, strict=True), start=1
        ):
            words = page.extract_words(**WORD_OPTIONS)
            if page_no == 1:
                as_of = _read_as_of(words)
            table = tables[name]
            if not table.value_column:  # the table's first page
                table.value_column = _value_column(words)
            _read_page(_page_lines(words, page.height), table, seen[name], page_no)

    if as_of != file_date:
        raise ValueError(f"{path.name}: page 1 says 'Data as of' {as_of}")
    for table in tables.values():
        _verify_table(table, path.name)
    return ReportExtract(path=path, as_of=as_of, creator=creator, tables=tables)


# =============================================================================
# 5. Per-file transform
# =============================================================================


def transform_file(path: Path, manifest: TransformManifest) -> pl.DataFrame:
    """Extract one report and return its source rows, one per printed row.

    Columns: year, month, table, label_key, label_raw, num. The two Grand
    Total rows are kept (label_key GRANDTOTAL) so main() can check they agree.
    """
    report = extract_report(path)
    year, month = report.as_of.year, f"{report.as_of.month:02d}"
    country, offense = report.tables[COUNTRY], report.tables[OFFENSE]

    # The country rows partition the stock (one citizenship per inmate) and
    # reconcile exactly in every release; the offense rows overlap and may only
    # meet or exceed it. Either failing means the layout changed.
    if country.row_sum != country.total:
        raise ValueError(
            f"{path.name}: country rows sum to {country.row_sum}, "
            f"Grand Total {country.total}"
        )
    if offense.row_sum < offense.total:
        raise ValueError(
            f"{path.name}: offense rows sum to {offense.row_sum}, below the "
            f"Grand Total {offense.total}"
        )

    records = [
        (table.name, GRAND_TOTAL_KEY, "Grand Total", table.total)
        for table in (country, offense)
    ] + [
        (table.name, key, label, value)
        for table in (country, offense)
        for key, label, value in table.rows
    ]
    df = pl.DataFrame(
        records,
        schema={
            "table": pl.Utf8,
            "label_key": pl.Utf8,
            "label_raw": pl.Utf8,
            "num": pl.Int64,
        },
        orient="row",
    ).with_columns(
        pl.lit(year, dtype=pl.Int32).alias("year"),
        pl.lit(month).alias("month"),
    )

    # A PDF has no line count to compare against, so the read-loss ledger uses
    # the tables' own value columns (raw) against the labelled rows extracted
    # (parsed); _verify_table has already required them to be equal.
    raw_rows = len(country.value_column) + len(offense.value_column)
    manifest.record_read_loss(year, path.name, raw_rows, df.height)
    manifest.record_file(
        path, year, report.creator, df.height, ["table", "label", "num_inmates"]
    )
    manifest.record_bronze(year, df.height)
    manifest.notes.setdefault("extraction", {})[path.name] = _extraction_note(report)
    logger.info(
        "%s: as of %s, Grand Total %d; %d country rows (sum %d), %d offense "
        "rows (sum %d, +%d); %d page-boundary repeats dropped",
        path.name,
        report.as_of,
        country.total,
        len(country.rows),
        country.row_sum,
        len(offense.rows),
        offense.row_sum,
        offense.row_sum - offense.total,
        country.boundary_duplicates + offense.boundary_duplicates,
    )
    return df


def _extraction_note(report: ReportExtract) -> dict:
    """Per-file extraction ledger for the manifest (the data review reads it)."""
    note: dict = {
        "as_of": report.as_of.isoformat(),
        "tableau_creator": report.creator,
        "grand_total": report.tables[COUNTRY].total,
    }
    for name, table in report.tables.items():
        note[name] = {
            "rows": len(table.rows),
            "row_sum": table.row_sum,
            "value_column_rows": len(table.value_column),
            "labelled_lines_read": table.lines_read,
            "page_boundary_duplicates": table.boundary_duplicates,
        }
    offense = report.tables[OFFENSE]
    note[OFFENSE]["overcount"] = offense.row_sum - offense.total
    note[OFFENSE]["overcount_pct"] = round(
        (offense.row_sum - offense.total) / offense.total, 4
    )
    return note


# =============================================================================
# 6. Source rows -> gold cells
# =============================================================================


def _check_vocabularies() -> None:
    """Static guards on the hand-authored vocabularies."""
    for variant, canonical in KNOWN_SPELLING_VARIANTS.items():
        if normalize_key(variant) != normalize_key(canonical):
            raise ValueError(f"{variant!r} no longer normalizes to {canonical!r}")
    for label, alias in COUNTRY_ALIASES.items():
        if label not in COUNTRY_LABELS:
            raise ValueError(f"Alias for unknown country label {label!r}")
        if alias not in CITIZENSHIP_COUNTRIES and alias not in (
            CITIZENSHIP_UNKNOWN_LABELS
        ):
            raise ValueError(f"Alias target {alias!r} is not a shared label")
    if len(OFFENSE_GROUP_MAP) != sum(len(v) for v in OFFENSE_GROUPS.values()):
        raise ValueError("An offense label is listed in two groups")


def _resolve_labels(
    source: pl.DataFrame, table: str, label_by_key: dict[str, str]
) -> pl.DataFrame:
    """Attach each row's canonical label via its normalized key; stop on unseen keys."""
    rows = source.filter(
        (pl.col("table") == table) & (pl.col("label_key") != GRAND_TOTAL_KEY)
    ).with_columns(
        pl.col("label_key").replace_strict(label_by_key, default=None).alias("label")
    )
    unknown = rows.filter(pl.col("label").is_null())
    if unknown.height:
        pairs = sorted(set(zip(unknown["label_key"], unknown["label_raw"])))
        raise ValueError(
            f"Unseen {table} labels (key, printed): {pairs}. Add each to the "
            f"topic's {table} vocabulary before re-running."
        )
    return rows


def _with_citizenship(rows: pl.DataFrame) -> pl.DataFrame:
    """GDC label -> topic-local alias -> the shared 22-country vocabulary."""
    return rows.with_columns(
        pl.col("label").replace(COUNTRY_ALIASES).alias("_shared_label")
    ).with_columns(citizenship_key_expr("_shared_label").alias("citizenship_country"))


def _grid(
    cells: pl.DataFrame, months: pl.DataFrame, col: str, values: list[str]
) -> pl.DataFrame:
    """Zero-fill one breakdown over its full vocabulary for every month."""
    full = months.join(pl.DataFrame({col: values}), how="cross")
    return full.join(cells, on=["year", "month", col], how="left").with_columns(
        pl.col(KEY_METRIC).fill_null(0)
    )


def build_gold(source: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """Aggregate the printed rows into the gold cells for every month."""
    months = source.select("year", "month").unique().sort("year", "month")

    # The Grand Total is printed atop both tables; the two must agree.
    totals = (
        source.filter(pl.col("label_key") == GRAND_TOTAL_KEY)
        .group_by("year", "month")
        .agg(pl.col("num").min().alias("lo"), pl.col("num").max().alias("hi"))
    )
    if totals.filter(pl.col("lo") != pl.col("hi")).height:
        raise ValueError(f"Grand Totals disagree between tables:\n{totals}")
    total_rows = totals.select(
        "year",
        "month",
        pl.lit(ALL).alias("citizenship_country"),
        pl.lit(ALL).alias("offense_group"),
        pl.col("lo").alias(KEY_METRIC),
    )

    # Country rows: canonical label -> shared vocabulary; several GDC labels
    # collapse into `other`, and summing them is exact (they partition).
    country = _with_citizenship(_resolve_labels(source, COUNTRY, COUNTRY_LABEL_BY_KEY))
    effective = dict(
        country.select("label", "citizenship_country").unique().iter_rows()
    )
    manifest.record_categorical(
        "citizenship_country",
        effective,
        country["label"],
        country["citizenship_country"],
    )
    country_cells = country.group_by("year", "month", "citizenship_country").agg(
        pl.col("num").sum().alias(KEY_METRIC)
    )

    # Offense rows: canonical label -> group. A group sums its codes' counts,
    # i.e. inmate-offense pairs within the group (module docstring).
    offense = _resolve_labels(source, OFFENSE, OFFENSE_LABEL_BY_KEY).with_columns(
        pl.col("label").replace_strict(OFFENSE_GROUP_MAP).alias("offense_group")
    )
    manifest.record_categorical(
        "offense_group", OFFENSE_GROUP_MAP, offense["label"], offense["offense_group"]
    )
    offense_cells = offense.group_by("year", "month", "offense_group").agg(
        pl.col("num").sum().alias(KEY_METRIC)
    )

    country_grid = _grid(
        country_cells, months, "citizenship_country", CITIZENSHIP_VALUES
    ).with_columns(pl.lit(ALL).alias("offense_group"))
    offense_grid = _grid(
        offense_cells, months, "offense_group", OFFENSE_GROUP_VALUES
    ).with_columns(pl.lit(ALL).alias("citizenship_country"))
    _record_label_notes(source, country, offense, country_grid, offense_grid, manifest)

    cols = ["year", "month", "citizenship_country", "offense_group", KEY_METRIC]
    return pl.concat(
        [total_rows.select(cols), country_grid.select(cols), offense_grid.select(cols)]
    ).with_columns(
        pl.lit(None, dtype=pl.Utf8).alias("county_fips"),
        pl.lit("state").alias("detail_level"),
    )


def _record_label_notes(
    source: pl.DataFrame,
    country: pl.DataFrame,
    offense: pl.DataFrame,
    country_grid: pl.DataFrame,
    offense_grid: pl.DataFrame,
    manifest: TransformManifest,
) -> None:
    """Manifest notes for the label resolution and the zero-fill."""
    # Every printed spelling that differs from its canonical label, per table
    # (the auditable half of the normalized-key join).
    spellings: dict[str, dict[str, str]] = {}
    for name, rows in ((COUNTRY, country), (OFFENSE, offense)):
        pairs = rows.select("label_raw", "label").unique()
        spellings[name] = dict(
            sorted(pairs.filter(pl.col("label_raw") != pl.col("label")).iter_rows())
        )
    manifest.add_note("label_spellings", spellings)
    manifest.add_note(
        "label_keys",
        {
            "country_keys_seen": country["label_key"].n_unique(),
            "offense_keys_seen": offense["label_key"].n_unique(),
            "keys_with_more_than_one_spelling": int(
                source.group_by("table", "label_key")
                .agg(pl.col("label_raw").n_unique().alias("n"))
                .filter(pl.col("n") > 1)
                .height
            ),
        },
    )
    manifest.add_note("country_aliases", dict(COUNTRY_ALIASES))
    manifest.add_note(
        "offense_group_scheme",
        {
            "basis": (
                "GDC Inmate Statistical Profile six broad crime categories "
                "(Violent, Sex Crime, Property, Drug, Habit/DUI, Other), Drug "
                "split into drug_trafficking / drug_other; per-code assignment "
                "by this platform (see transform docstring)"
            ),
            "codes_per_group": {g: len(v) for g, v in OFFENSE_GROUPS.items()},
            "codes_seen_per_group": {
                g: int(n)
                for g, n in offense.group_by("offense_group")
                .agg(pl.col("label").n_unique())
                .sort("offense_group")
                .iter_rows()
            },
        },
    )
    zero_filled = {
        "citizenship_country": _zero_counts(country_grid),
        "offense_group": _zero_counts(offense_grid),
    }
    manifest.add_note("zero_filled_cells_by_year", zero_filled)
    logger.info(
        "Zero-filled cells (absent from the report = real zero): %s", zero_filled
    )


def _zero_counts(grid: pl.DataFrame) -> dict[str, int]:
    return {
        str(year): int(n)
        for year, n in grid.filter(pl.col(KEY_METRIC) == 0)
        .group_by("year")
        .len()
        .sort("year")
        .iter_rows()
    }


# =============================================================================
# 7. Contract
# =============================================================================


def _partition_sql(part_col: str, other_col: str, violation: str) -> str:
    """Pivot a month's total against the sum of one breakdown's parts.

    One scan with conditional aggregation (never a self-join, §15b); the
    parts are the rows that pin `part_col` and leave `other_col` at 'all'.
    """
    return (
        "SELECT COUNT(*) FROM ("
        "SELECT year, month, "
        f"MAX(CASE WHEN {part_col} = 'all' AND {other_col} = 'all' "
        f"THEN {KEY_METRIC} END) AS total, "
        f"SUM(CASE WHEN {part_col} <> 'all' AND {other_col} = 'all' "
        f"THEN {KEY_METRIC} END) AS parts "
        "FROM {object} GROUP BY year, month"
        f") WHERE total IS NOT NULL AND parts IS NOT NULL AND ({violation})"
    )


QUALITY_CHECKS: list[dict] = [
    {
        "name": "country_breakdown_reconciles_to_total",
        "description": (
            "Per month, the citizenship_country rows (offense_group = 'all') "
            "sum exactly to the Grand Total: one citizenship per inmate, and "
            "held with zero residual in every release. A residual means the "
            "report layout changed."
        ),
        "dimension": "accuracy",
        "query": _partition_sql(
            "citizenship_country", "offense_group", "parts <> total"
        ),
        "mustBe": 0,
    },
    {
        "name": "offense_breakdown_at_least_total",
        "description": (
            "Per month, the offense_group rows (citizenship_country = 'all') "
            "sum to AT LEAST the Grand Total: an inmate serving for two "
            "offenses counts under both, so the parts overlap."
        ),
        "dimension": "consistency",
        "query": _partition_sql(
            "offense_group", "citizenship_country", "parts < total"
        ),
        "mustBe": 0,
    },
    {
        "name": "offense_overcount_bounded",
        "description": (
            "Per month, the offense_group rows exceed the Grand Total by at "
            f"most {MAX_OFFENSE_OVERCOUNT:.0%} (about 3% in every release to "
            "date). A fixed reviewed ceiling: an extraction regression that "
            "double-counts rows would exceed it."
        ),
        "dimension": "accuracy",
        "query": _partition_sql(
            "offense_group",
            "citizenship_country",
            f"parts > total * {1 + MAX_OFFENSE_OVERCOUNT}",
        ),
        "mustBe": 0,
    },
    {
        "name": "breakdowns_never_crossed",
        "description": (
            "Structural: no row pins both citizenship_country and "
            "offense_group - the report never crosses the two breakdowns."
        ),
        "dimension": "consistency",
        "query": (
            "SELECT COUNT(*) FROM {object} WHERE citizenship_country <> 'all' "
            "AND offense_group <> 'all'"
        ),
        "mustBe": 0,
    },
    {
        "name": "complete_grid_every_month",
        "description": (
            f"Structural: every month carries exactly {ROWS_PER_MONTH} rows - "
            "the Grand Total, every citizenship_country value and every "
            "offense_group value, zero-filled."
        ),
        "dimension": "completeness",
        "query": (
            "SELECT COUNT(*) FROM (SELECT year, month, COUNT(*) AS n, "
            "SUM(CASE WHEN citizenship_country = 'all' AND offense_group = 'all' "
            "THEN 1 ELSE 0 END) AS totals FROM {object} GROUP BY year, month) "
            f"WHERE n <> {ROWS_PER_MONTH} OR totals <> 1"
        ),
        "mustBe": 0,
    },
    {
        "name": "state_rows_only",
        "description": (
            "Structural: county_fips is NULL on every row - the report is "
            "statewide and has no county or facility field."
        ),
        "dimension": "consistency",
        "query": "SELECT COUNT(*) FROM {object} WHERE county_fips IS NOT NULL",
        "mustBe": 0,
    },
    {
        "name": "counts_complete",
        "description": (
            "No count is NULL: GDC publishes every cell and absent "
            "breakdown values are real zeros."
        ),
        "dimension": "completeness",
        "query": f"SELECT COUNT(*) FROM {{object}} WHERE {KEY_METRIC} IS NULL",
        "mustBe": 0,
    },
]


def _limitations(facts: dict) -> str:
    return " ".join(
        [
            "A STOCK, NOT A FLOW. Each figure is the number of inmates in "
            "Georgia Department of Corrections custody who held an active "
            "immigration (deportation) detainer on the report's as-of date; "
            "the same person is counted again every month until released or "
            "transferred. Months cannot be summed, there is no annual total, "
            "and a month-over-month difference is net change in the stock, "
            "not new detainers.",
            f"Coverage is sparse: only {facts['present']} are held. "
            "GDC overwrites the report at one URL each month and keeps no "
            "archive, so a month exists here only if it was downloaded while "
            "it was live or the Internet Archive captured it; the rest "
            f"({facts['missing']}) are gone. A time series must break across "
            "the gaps, never interpolate.",
            "year and month come from the report's 'Data as of' date - a "
            "calendar month, not a federal or state fiscal year - and month is "
            "the as-of MONTH: the August 2025 report is as of Friday 29 August "
            "(the last business day), the others the month's last day.",
            "Two breakdowns of one total, never crossed: each row pins either "
            "citizenship_country or offense_group and leaves the other at "
            "'all', so a query that pins both returns nothing - GDC does not "
            "publish offense by country.",
            "citizenship_country partitions the total exactly (one "
            "citizenship per inmate). It uses the immigration domain's shared "
            "vocabulary - the 22 countries most frequent in Georgia "
            "enforcement records, 'other' for every other country, 'unknown' "
            "for GDC's 'Null' row (inmates with no recorded citizenship, "
            "published from December 2025 on) - with GDC's 'RUSSIAN "
            "FEDERATION' mapped to russia. GDC notes that no inmate with an "
            "active detainer has U.S. dual citizenship.",
            "offense_group rows OVERLAP and must not be summed or used as a "
            "partition. GDC counts an inmate serving for two offenses under "
            f"both, so its offense rows sum {facts['overcount_pct']} above the "
            f"Grand Total ({facts['overcount']}); grouping GDC's 134 offense "
            "codes adds "
            "further overlap wherever one inmate holds two codes in the same "
            "group. A group's value is therefore inmate-offense pairs - an "
            "upper bound on the distinct inmates in it. Never derive the total "
            "from the offense rows, and compute an offense share against the "
            "Grand Total (the all/all row), never against the sum of the "
            "groups; such shares can add to more than 100%.",
            "The seven offense groups are this platform's grouping of GDC's "
            "offense codes, modelled on the six broad crime categories GDC "
            "uses in its Inmate Statistical Profile (violent, sex crime, "
            "property, drug, habitual traffic/DUI, other) with drug split into "
            "trafficking under O.C.G.A. 16-13-31 and all other drug offenses. "
            "GDC does not publish its code-to-category table; the assignment "
            "reproduces GDC's own category totals for a December 2025 profile "
            "to within one inmate. The code-to-group map is on the topic's "
            "transform manifest.",
            "Statewide only: the report covers the GDC prison system as a "
            "whole and has no county or facility field, so county_fips is "
            "always NULL. It counts state inmates only - not people in county "
            "jails or ICE detention; for the detainers ICE issues to Georgia "
            "jails and prisons, as ICE records them, see "
            "immigration/ice_detainers.",
            "GDC publishes every cell, single-inmate rows included; this is a "
            "published government aggregate, so no small-cell suppression is "
            "applied and every 0 is a real zero (a country or offense group "
            "the month's report does not list).",
        ]
    )


def _month_name(index: int) -> str:
    year, month0 = divmod(index, 12)
    return date(year, month0 + 1, 1).strftime("%B %Y")


def _limitation_facts(manifest: TransformManifest, source: pl.DataFrame) -> dict:
    """Coverage and overcount figures for the limitations prose, from this run."""
    # Months as a running index (year * 12 + month - 1) so the gap between the
    # first and last report can be enumerated.
    have = {
        year * 12 + int(month) - 1
        for year, month in source.select("year", "month").unique().rows()
    }
    span = range(min(have), max(have) + 1)
    present = [_month_name(i) for i in span if i in have]
    missing = [_month_name(i) for i in span if i not in have]
    offense = [v["offense"] for v in manifest.notes["extraction"].values()]
    counts = [o["overcount"] for o in offense]
    pcts = [o["overcount_pct"] for o in offense]
    return {
        "present": f"{len(present)} monthly reports ({', '.join(present)})",
        "missing": ", ".join(missing),
        "overcount": f"{min(counts)}-{max(counts)} inmates a month",
        "overcount_pct": f"{min(pcts) * 100:.1f}-{max(pcts) * 100:.1f}%",
    }


USAGE = (
    "Star-schema fact table of state rows only (county_fips is always NULL). "
    "Pin a month - the figure is a stock, never sum months - and keep one of "
    "citizenship_country / offense_group at 'all'. The all/all row is the "
    "headline total; take any share against it. Read directly with DuckDB "
    "over Parquet."
)


def _example_queries(year: int, month: str) -> list[dict]:
    """Three queries that respect the shape: the series, and each breakdown."""
    latest = f"year = {year} AND month = '{month}'"
    return [
        {
            "description": "Statewide total on each report's as-of date",
            "query": (
                f"SELECT year, month, {KEY_METRIC} FROM {TOPIC} "
                "WHERE citizenship_country = 'all' AND offense_group = 'all' "
                "ORDER BY year, month"
            ),
        },
        {
            "description": f"Citizenship breakdown, {year}-{month}",
            "query": (
                f"SELECT citizenship_country, {KEY_METRIC} FROM {TOPIC} "
                f"WHERE {latest} AND offense_group = 'all' "
                f"ORDER BY {KEY_METRIC} DESC"
            ),
        },
        {
            "description": (
                f"Offense groups as a share of all inmates, {year}-{month} "
                "(groups overlap; shares can sum past 100%)"
            ),
            "query": (
                f"SELECT offense_group, {KEY_METRIC}, {KEY_METRIC} * 1.0 / "
                f"MAX(CASE WHEN offense_group = 'all' THEN {KEY_METRIC} END) "
                f"OVER () AS share_of_inmates FROM {TOPIC} "
                f"WHERE {latest} AND citizenship_country = 'all' "
                f"ORDER BY {KEY_METRIC} DESC"
            ),
        },
    ]


CONTRACT_COLUMNS: list[dict] = [
    {
        "name": "year",
        "type": "int32",
        "nullable": False,
        "example": 2026,
        "description": (
            "Calendar year of the report's 'Data as of' date - not a federal "
            "or state fiscal year."
        ),
    },
    {
        "name": "month",
        "type": "string",
        "nullable": False,
        "validValues": MONTHS,
        "example": "08",
        "short_description": "Month of the report's as-of date.",
        "description": (
            "Calendar month of the report's 'Data as of' date, '01'-'12' "
            "(the month, not the day: the August 2025 report is as of Friday "
            "29 August). There is NO 'all' annual row - the figure is a stock "
            "of inmates on one day, and months cannot be summed. Only the "
            "months GDC's overwritten report was captured for exist; see "
            "limitations."
        ),
    },
    {
        "name": "county_fips",
        "type": "string",
        "description": (
            "Always NULL: the report covers Georgia's state prison system as "
            "a whole and has no county or facility field."
        ),
    },
    {
        "name": "citizenship_country",
        "type": "string",
        "nullable": False,
        "validValues": [ALL] + CITIZENSHIP_VALUES,
        "example": "mexico",
        "short_description": "Country of citizenship (22 named, else 'other').",
        "description": (
            "The inmate's country of citizenship as GDC records it, mapped to "
            "the immigration domain's shared vocabulary: the 22 countries most "
            "frequent in Georgia enforcement records, 'other' for every other "
            "country (GDC lists 93 across the six reports), 'unknown' for "
            "GDC's 'Null' row (no recorded citizenship); 'all' = every "
            "inmate. GDC's 'RUSSIAN FEDERATION' is russia and 'KOREA, "
            "REPUBLIC OF' is south_korea. The country rows partition the "
            "total exactly. Rows that pin a country carry offense_group = "
            "'all' - the report never crosses the breakdowns."
        ),
    },
    {
        "name": "offense_group",
        "type": "string",
        "nullable": False,
        "validValues": [ALL] + OFFENSE_GROUP_VALUES,
        "example": "violent",
        "short_description": "Offense group (the groups overlap; see limitations).",
        "description": (
            "Group of the offense the inmate is serving time for, collapsed "
            "from GDC's 134 offense codes on the model of GDC's own broad "
            "crime categories: 'violent' (homicide, assault, kidnapping, "
            "robbery, cruelty to children, firearm possession during a "
            "crime, and trafficking a person for sexual servitude, which GDC "
            "counts as violent rather than as a sex crime), 'sex_offense' "
            "(rape, child molestation, sexual battery, "
            "sexual exploitation of children, sex-offender registration), "
            "'property' (burglary, theft, forgery and fraud, criminal damage, "
            "arson, racketeering), 'drug_trafficking' (trafficking under "
            "O.C.G.A. 16-13-31, including manufacturing methamphetamine), "
            "'drug_other' (possession, possession with intent, sale), "
            "'traffic_dui' (habitual traffic violator, hit-and-run, "
            "motor-vehicle law), 'other' (obstruction, fleeing police, "
            "weapons possession by a felon, gang participation, and the "
            "rest); 'all' = every inmate. The groups OVERLAP: an inmate "
            "serving for two offenses counts in both groups (or twice in one), "
            "so the groups sum above the total. Rows that pin a group carry "
            "citizenship_country = 'all'."
        ),
    },
    {
        "name": KEY_METRIC,
        "type": "int64",
        "unit": "count",
        "key_metric": True,
        "example": 2012,
        "short_description": "Inmates held with an active ICE deportation detainer.",
        "description": (
            "Inmates in Georgia Department of Corrections custody with an "
            "active immigration (deportation) detainer on the report's as-of "
            "date. On the all/all row: GDC's Grand Total, a count of distinct "
            "inmates. On a citizenship_country row: the inmates of that "
            "citizenship (the rows sum exactly to the total). On an "
            "offense_group row: inmate-offense pairs within the group - an "
            "inmate serving for two offenses counts under each, so the group "
            "rows sum about 3% above the total and a group's value is an upper "
            "bound on its distinct inmates; take offense shares against the "
            "all/all total. A stock: do not sum across months. A 0 is a real "
            "zero."
        ),
    },
]


def write_contract(source: pl.DataFrame, manifest: TransformManifest) -> None:
    """Emit the ODCS contract; coverage facts come from this run's extraction."""
    years = source["year"]
    latest_year, latest_month = (
        source.select("year", "month").unique().sort("year", "month").row(-1)
    )
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=(
            "Inmates in Georgia Department of Corrections custody who hold an "
            "active immigration (deportation) detainer, from GDC's monthly "
            "'O.C.G.A. 42-1-11.4 Monthly Report - Detainers for Deportation'. "
            "A point-in-time count on the report's as-of date (a month-end), "
            "statewide, with the total broken down by the inmate's country of "
            "citizenship and, separately, by offense group. Only the months "
            "whose report was captured exist; GDC overwrites the report monthly "
            "and keeps no archive."
        ),
        title="Georgia Prison Inmates with Deportation Detainers",
        summary=(
            "Georgia state-prison inmates held with an active ICE deportation "
            "detainer on a month-end date, by citizenship country and offense "
            "group."
        ),
        columns=CONTRACT_COLUMNS,
        source=(
            "Georgia Department of Corrections - O.C.G.A. 42-1-11.4 Monthly "
            "Report, Detainers for Deportation (earlier months via the Internet "
            "Archive's Wayback Machine)"
        ),
        source_url=SOURCE_URL,
        update_frequency="monthly",
        year_range=(int(years.min()), int(years.max())),
        limitations=_limitations(_limitation_facts(manifest, source)),
        usage=USAGE,
        example_queries=_example_queries(latest_year, latest_month),
        quality_checks=QUALITY_CHECKS,
        dependent_filters=[
            {
                "primary": "citizenship_country",
                "dependent": "offense_group",
                "note": (
                    "The report never crosses the two breakdowns: "
                    "offense_group values other than 'all' exist only under "
                    "citizenship_country 'all', and country values other than "
                    "'all' only under offense_group 'all'. Keep one of the two "
                    "at 'all'."
                ),
            },
        ],
        # No suppression anywhere: GDC publishes every cell and the topic is
        # exempt from the domain's county small-cell rule (it has no county
        # rows at all), so every 0 is real and no count is ever NULL.
        suppressed_to_null=False,
        zero_is_real=True,
        default_detail="states",
        non_additive=[
            {
                "column": "offense_group",
                "reason": (
                    "An inmate serving for two offenses counts in each offense group, "
                    "so the groups overlap and add up to about 3% more than the Grand "
                    "Total (the all/all row)."
                ),
            },
            {
                "column": "month",
                "reason": (
                    "Each report is a stock on one day: the same inmate is counted "
                    "again in every month's report, so months never add up to a yearly "
                    "total."
                ),
            },
        ],
        search_aliases={
            "en": [
                "ICE holds",
                "immigration holds",
                "deportation holds",
                "foreign-born inmates",
                "noncitizen prisoners",
                "immigrant inmates",
                "crimes by inmates",
                "prison detainer list",
            ],
            "es": [
                "retenciones migratorias",
                "órdenes de detención ICE",
                "reclusos extranjeros",
                "inmigrantes en prisión",
                "migrantes presos",
                "presos indocumentados",
                "inmigración y cárceles",
                "crimen y deportación",
                "delitos y deportaciones",
                "deportación de presos",
            ],
        },
    )


# =============================================================================
# 8. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)
    _check_vocabularies()

    # 1. Extract every monthly PDF (each verified complete against its own
    #    value columns), one frame of printed rows per file.
    frames = [
        transform_file(path, manifest)
        for path in list_bronze_files(BRONZE_DIR, extensions=[".pdf"])
    ]
    if not frames:
        raise FileNotFoundError(f"No bronze PDFs in {BRONZE_DIR}")
    source = pl.concat(frames)
    dup_months = source.select("year", "month").unique().height != len(frames)
    if dup_months:
        raise ValueError("Two bronze files report the same month")

    # 2. Aggregate the printed rows into the gold cells, harmonize.
    gold = build_gold(source, manifest)
    gold = harmonize_columns([gold], STANDARD_COLUMNS, TARGET_TYPES)[0]

    # 3. Geography nulling (a no-op: every row is a state row, but routed
    #    through the shared rules so transform and validator cannot diverge),
    #    then the collision guard and the dedup safety net. Tie-break: none is
    #    needed - each cell is built once by aggregation and a month's file is
    #    unique - so the dedup can only ever see identical rows.
    gold = null_aggregate_geography(
        gold, "detail_level", IMMIGRATION_DOMAIN_CONFIG["detail_level_geography_rules"]
    )
    assert_no_natural_key_collisions(gold, NATURAL_KEYS, METRIC_COLUMNS)
    gold = deduplicate_by_levels(
        gold,
        {"state": [k for k in NATURAL_KEYS if k != "county_fips"]},
        sort_col=KEY_METRIC,
    )
    # No §4b masks: every value is a non-negative published count.

    spikes = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spikes.status != "pass":
        logger.warning("NULL-rate spikes: %s", spikes.details)
    validate_output(
        gold,
        required_non_null=["year", "month", "citizenship_country", "offense_group"],
        log_only=False,
    )

    # 4. Manifest stats on the final frame, export, manifest.
    manifest.add_note(
        "row_flow",
        (
            "bronze rows = printed rows per report (two Grand Totals plus every "
            "country and offense row); gold = per month 1 total + "
            f"{len(CITIZENSHIP_VALUES)} citizenship_country + "
            f"{len(OFFENSE_GROUP_VALUES)} offense_group cells. The drop is "
            "aggregation of GDC labels into the two vocabularies (every printed "
            "row is summed into a cell), not filtering; zero-filled cells add "
            "rows for values a month does not list."
        ),
    )
    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    export_to_parquet(
        gold,
        GOLD_DIR,
        STANDARD_COLUMNS,
        detail_level_files=IMMIGRATION_DETAIL_LEVEL_FILES,
    )
    manifest.write(GOLD_DIR)

    # 5. Contract.
    write_contract(source, manifest)

    # 6. ALWAYS LAST: validate the gold against the contract just emitted.
    run_topic_validation(GOLD_DIR)
    logger.info("%s transform complete", TOPIC)


if __name__ == "__main__":
    main()

"""Transform OASIS Births into prenatal_care.

Inadequate prenatal care on the Kotelchuck index, late (third-trimester) or no
prenatal care, and fewer than 5 prenatal care visits, among births to
Georgia-resident mothers, by the mother's county of residence, Georgia and its
159 counties, 2000-2025 (none published 2008-2014): OASIS's percent of the
group's births with the measure (key metric), the births with the measure and
all births; overall, by the mother's race and ethnicity (platform race
groups), by the mother's age and by the payer for the delivery, never crossed.

Bronze: the shared directory ``data/bronze/health/oasis/dtt_birth`` (the
Births module's GetData responses; this topic reads the ``none``,
``race-eth``, ``mage``, ``payer`` and ``ses`` requests, one response each a
year), resolved through the ``&id007`` anchor this topic's ``bronze:`` field
shares with ``breastfeeding`` in ``topic-status.yaml``. No population is read.
Reading, the summary cross-checks, the one-way race and mother's-age rows, the
race residual and the race recording break are the births helper
``src/etl/health/oasis/_births.py``; the payer rows, the percent proof, the
no-births mask, the shared columns, checks and prose are the births percent
helper ``src/etl/health/oasis/_birth_pct.py`` (in known-status mode). This
file supplies the measures, their published and inexact years, pins, facts
and prose.

Measure-family verdict (§2a; the bronze report's Measure-Family Assessment,
SPLIT REQUIRED: this topic is family 3, "prenatal care adequacy"): each
measure is a characteristic of the same event, a live birth, recorded on the
birth certificate, and each count is a subset of the births. OASIS publishes
three prenatal care measures (its definitions page, DefBirth.html):

- **inadequate_kotelchuck**: inadequate care on the Kotelchuck (APNCU) index,
  which combines the month care began, the number of visits and the
  gestational age (ACOG's visit schedule);
- **late_or_no_care**: care beginning after the second trimester, or none;
- **fewer_than_5_visits**: fewer than 5 prenatal care visits.

They overlap (a birth with no care counts in all three; late care and few
visits usually make care inadequate) but do not nest: late_or_no_care exceeds
inadequate_kotelchuck on 453 rows, 398 of them in 2024-2025 (decision 7), and
fewer_than_5_visits exceeds it on 501. They are rows of one ``care_measure``
categorical (one key metric, the percent; no total, ``non_additive``). No
measure of adequate or early care is published (OASIS has no "first
trimester" measure on this page).

Key metric (§4c): ``pct_of_births`` (``proportion``), OASIS's percent / 100.
**No ``metric_component``** (decision 3): OASIS's denominator is the births
whose care is recorded, not ``num_births``.

Decisions (the run report lists each as made here):

1. **Years 2000-2025**, every bronze year (``_births.EXPECTED_YEARS``), with
   no figure where OASIS publishes none: **2008-2014 for every measure and 2007
   for late_or_no_care and inadequate_kotelchuck** carry OASIS's code ``-4``
   ("too many missing records (>20%) to report a valid figure", ``_dtt.
   NEG_CODES``) on every row and breakdown, count and percent alike
   (``count_codes={-4}``, ``pct_codes={-5, -4}``); both are NULL there and
   ``num_births`` is kept. OASIS applies ``-4`` to whole years, never to a
   single place (checked: ``BLACKOUT``, ``check_blackout`` and a quality
   check). Those rows stay in gold (the full grid every year), so a question
   about 2010 gets OASIS's reason, not a missing year.
2. **Rows.** Georgia and its 159 counties x ``care_measure`` (3) x one-way
   breakdowns: ``demographic`` (``all``, seven race groups, ``race_unknown``),
   ``mother_age`` (nine groups) and ``payer`` (the payers served that year,
   from 2008), each total once: 160 x 18-25 x 3 = 8,640-12,000 rows a year
   (270,240 in all). ``race_unknown`` is all minus the seven
   race groups for both counts, with no percent (``_birth_pct`` decision 5).
3. **The denominator is births whose care is recorded, not all births**
   (OASIS's definitions: "Records with unknown values for this selected
   measure are excluded from the denominator"). Proved on every row of every
   breakdown, SES included: the implied denominator (count x 100 / percent) is
   the group's births minus a whole number of births, in **every published
   year** of every measure (each lists all its published years as
   ``inexact_years``). Georgia leaves out 676 (fewer_than_5_visits, 2025) to
   20,874 births a year (fewer_than_5_visits, 2007; 13.8%), so the percent
   runs up to 2.85 percentage points above count / births for Georgia and up
   to 88 points in a small group as OASIS publishes it (on the rows served
   up to 17 points, Burke 2001: the 20%-missing mask NULLs the rest; the
   prose quotes the served figure, data-review-claude Fix 3 of 2026-10-30
   round 2); 18 county rows with every breakdown at
   'all' (108 county rows of any breakdown) leave out over half their births.
   Births is therefore not the percent's denominator: **neither
   count is a ``metric_component``** (the helper's guidance for a wide gap;
   the catalog's "Percents exclude unknowns"), and no exact pooled figure
   exists (OASIS does not publish its denominator).
4. **Payer and SES percents are valid** (each group's own births with
   recorded care, decision 3, proved), unlike OASIS's payer and SES *rates*.
   Payer is a one-way categorical (as ``birth_outcomes`` does); the payer is
   recorded only from 2008, so payer rows start then (decision 5c, below),
   and with no figure in 2008-2014 a payer's percents start in 2015. SES rows stay in
   bronze (no SES demographic category yet).
5. **Withheld percents.** OASIS codes the percent ``-5`` exactly on 1-4
   births with the measure (NULL); ``null`` is zero. No other code appears.
6. **No births, no percent** (our mask, §4b, the helper's decision 4): where
   a group had no births in the place OASIS shows a percent of 0; NULL,
   counted per measure and year on the manifest.
7. **Breaks, pinned, not masked; a-d are named inside Data Talk's cut, the
   2024 rise after it (data-review-claude Fix 1):**
   a. the revised (2003) birth certificate, adopted mid-2007, changed the
      prenatal care items (date of the first visit instead of the month care
      began); with nothing published 2008-2014, 2000-2007 (old certificate;
      2007 mixes both) and 2015-2025 are two series, never compared
      (Georgia's Kotelchuck percent 13.2% in 2006, 19.4% in 2015);
   b. late_or_no_care jumps statewide in 2016 (5.7% to 8.8%, then 5.6% in
      2017) and from 2019 (9.5%) while the Kotelchuck percent holds near 19%,
      in exactly the years far fewer births have unknown timing: our reading
      is that records with no recorded start of care were counted as no care
      in some years and as unknown in others (``LATE_BREAK``);
   c. in Catoosa, Dade and Walker (the Tennessee border) late_or_no_care is
      91-96% in 2024-2025 (7-11% in 2023), while OASIS has Kotelchuck status
      for only 10-18% of their births, so their Kotelchuck percents (50-64%)
      top the county ranking on a handful of births: the same reading,
      probably records of births in Tennessee hospitals (``BORDER_LATE``,
      ``border_facts``);
   d. Glynn's fewer_than_5_visits is 22-43% and its Kotelchuck percent
      31-49% in 2015-2021 (5-6% and 19-22% from 2023; the highest Kotelchuck
      percent of any county with 200+ births in 2016-2021), and its
      late_or_no_care swings between 3.8% and 44.5% (``glynn_facts``);
   e. after the cut: in 2024 all three measures rise statewide, led by a few
      counties (Chatham's fewer_than_5_visits 12.1%, 22.2%, 10.9% in
      2023-2025; Richmond's 5.8% to 17.1%).
8. **The 2007-2008 race recording break** (``_births``' prose and pins: the
   same births as every births topic) is caveated, not masked; race groups
   have figures only in 2000-2007 and from 2015.
9. **Pinned figures** (``PINS``, ``GEORGIA_LEFT_OUT``, the break pins):
   Georgia's 2025 Kotelchuck percent (21.34%, 25,255 of 125,143 births) and
   Fulton's (21.60%), among others. A re-pull that moves one stops the run.
10. **The SES check is NULL-aware** (``_birth_pct._prove_ses``): in the
    ``-4`` years OASIS's Selected SES Vulnerability Total is NULL, and so is
    the sum of the five SES groups wherever one is coded (folded into the
    helper at its second pass; this topic's local stand-in retired).

Reading: bronze is gzipped JSON API responses, which ``read_bronze_file``
does not read; each response goes through the shared decoder
(``_dtt.decode``), which raises unless the value count is a whole number of
copies of rows x measures and every copy agrees with the first. Rows per
response are on the manifest (``files_processed``); every decoded row not
carried to gold is recorded as filtered with its reason. Each kept wide row
becomes three gold rows (one per measure).

Dedup tie-break: a documented no-op. Each (year, place, demographic,
mother_age, payer, care_measure) is built once; ``sort_col`` = ``num_births``
would keep the published births were a key ever repeated, and the collision
guard runs first (``_births.finish_year``).

**Shane's decisions of 2026-10-29** (the rule: drop a row where no value
can exist; keep it with NULLs where a value exists but is withheld), through
``_birth_pct``: payer rows only from 2008 (decision 5c, as ``births_by_payer``),
medicare rows only in 2013-2014 and peachcare only in 2013, 2014 and 2016
(decision 5a; their dropped rows have 0 births in every place, checked on
bronze); and OASIS's 20%-missing rule per row (decision 4,
``_birth_pct.mask_missing_share``): where more than 20% of a row's births have
an unknown value for the measure (births minus count / percent), its percent
and count are NULL, ``num_births`` kept, and ``race_unknown``'s count is NULL
where an input of it is. OASIS's figures (the pins) are checked before that
mask, the served figures after it.
Here it NULLs over a thousand rows (counted on the manifest), among them
Georgia's unknown-payer rows from 2015, 2015's asian, hispanic and 45_55
rows, and the Kotelchuck percents of Catoosa, Dade and Walker in 2024-2025
(decision 7c).

**The 2026-10-30 review fixes** (data-review-claude and -codex):

- **0 of 0** (claude Fix 3, codex Fix 1): ``zero_of_zero``, as
  breastfeeding: a 0% whose group OASIS's other rows prove has no birth of
  known care status is NULL (``_birth_pct.mask_no_known_status``, run after
  the pins), and since the orchestrator's ruling of 2026-10-30 (round 2) its
  count too (``_birth_pct.mask_missing_share``): all of its births are of
  unknown status, over decision 4's 20%.
- **The decision 4 extension** (the orchestrator's ruling): a 0% or
  withheld row whose breakdown's bound proves over 20% of its births of
  unknown status is masked too (``_birth_pct.mask_missing_share``).
- **Decision 3, the race mask** (the orchestrator's scope ruling; the births
  topic's share, ``_birth_pct.mask_unknown_race``): race groups' percent,
  count and ``num_births`` NULL where over 20% of a county-year's births
  have unknown race (2000-2012), so ``num_births`` equals the births
  topic's, NULLs included (claude Fix 5).
- The facts the prose quotes are the served gold's (claude Fixes 1-2): the
  withheld share, the border counties' 2023 late care and Glynn's late
  care ranges; the pins and checks stay on OASIS's figures, before the
  masks. The add-up sentences say where the masks break the sums (claude
  Fix 1).
- The count's NULLs are pinned to the masks' tallies outside OASIS's ``-4``
  years (``count_null_only_where_masked``; claude Fix 4).

**The round-2 reviews (2026-10-30)**, data-review-claude Fixes 1-3 and nits,
and the orchestrator's 0-of-0 ruling: the county race break quotes Tift's
masked 2011 figures as OASIS's and ends with ``_births.RACE_MASKED_NOTE``;
the add-up checks gain their bounded form (``_birth_pct._partition_bounded``,
``_counties_bounded``); the denominator sentence quotes the widest gap on
the served rows (``served_group_points_max``), not the masked rows'; the
add-up sentence gives the race mask's NULL ``num_births`` (2,037) apart from
its counts (742); the 0-of-0 rows' counts are NULL (above).

§4b masks: decision 6, the 0-of-0 mask, the 20%-missing mask and the race
mask. Percents above 1 cannot occur (count <=
births
is checked); counts are whole and >= 0. Extreme-but-conceivable percents
(1.0 on 41 served rows, each resting on at most 69 births with recorded
care) and
the recording artifacts of decision 7 are preserved as published.

Quality checks authored (§15b): the helper's (the percent at least count /
births with its denominator within the widest gap; withheld on 1-4 and
published otherwise; no percent without births; race_unknown without one;
count <= births; births the same on every measure; one breakdown per row;
race groups, mother's ages and payers add to all and counties to Georgia for
both counts where published; payer rows only in their years; the full grid;
the 20%-missing mask; tract_geoid NULL; year >= 2000; in known-status mode
the row's own proof), plus OASIS's ``-4`` years: no figure exactly there.

Usage:
    uv run python -m src.etl.health.oasis.prenatal_care.transform
"""

from __future__ import annotations

import gc
import logging
from collections.abc import Sequence
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _birth_pct as bp
from src.etl.health.oasis import _births as bh
from src.etl.health.oasis import _rate_topic as rt
from src.utils.metadata import write_data_dictionary
from src.utils.transformers import TransformManifest, validate_output
from src.utils.validators import check_null_rate_spikes, run_topic_validation

logger = logging.getLogger(__name__)

# =============================================================================
# 1. Configuration
# =============================================================================

TOPIC = "prenatal_care"
BRONZE_DIR = bh.BIRTH_DIR
GOLD_DIR = Path("data/gold/health/prenatal_care")

EXPECTED_YEARS = bh.EXPECTED_YEARS
YEARS_TEXT = bh.YEARS_TEXT

KOTELCHUCK, LATE, VISITS = (
    "inadequate_kotelchuck",
    "late_or_no_care",
    "fewer_than_5_visits",
)

# Decision 1: OASIS's -4 years (no figure for any place or group).
OLD_CERTIFICATE = tuple(range(2000, 2007))  # 1989 certificate, every measure
TRANSITION_YEAR = 2007  # the revised certificate came in mid-2007
NO_FIGURES = tuple(range(2008, 2015))  # -4 for every measure
COMPARABLE_FROM = 2015
REVISED = tuple(range(COMPARABLE_FROM, EXPECTED_YEARS[-1] + 1))
PUBLISHED: dict[str, tuple[int, ...]] = {
    KOTELCHUCK: OLD_CERTIFICATE + REVISED,
    LATE: OLD_CERTIFICATE + REVISED,
    VISITS: (*OLD_CERTIFICATE, TRANSITION_YEAR, *REVISED),
}
BLACKOUT: dict[str, tuple[int, ...]] = {
    m: tuple(y for y in EXPECTED_YEARS if y not in years)
    for m, years in PUBLISHED.items()
}
NOT_PUBLISHED_CODE = -4

# OASIS's measures, in headline order (decision 7: the Kotelchuck index is the
# steadiest series, so it leads). Decision 3: every published year leaves
# births of unknown care out of the denominator (proved, not assumed).
SETTING = bp.BirthPctTopic(
    measures=(
        bp.PercentMeasure(
            KOTELCHUCK,
            "Births Inadequate Kotelchuck Index",
            "Percent Births Inadequate Kotelchuck Index",
            "inadequate prenatal care on the Kotelchuck index",
            inexact_years=PUBLISHED[KOTELCHUCK],
        ),
        bp.PercentMeasure(
            LATE,
            "Births with Late or No Prenatal Care",
            "Percent Births with Late or No Prenatal Care",
            "prenatal care beginning after the second trimester, or none",
            inexact_years=PUBLISHED[LATE],
        ),
        bp.PercentMeasure(
            VISITS,
            "Births with <5 Prenatal Care Visits",
            "Percent Births with <5 Prenatal Care Visits",
            "fewer than 5 prenatal care visits",
            inexact_years=PUBLISHED[VISITS],
        ),
    ),
    category_col="care_measure",
    pct_col="pct_of_births",
    count_col="num_births_with_measure",
    payer=True,
    count_codes=frozenset({NOT_PUBLISHED_CODE}),
    pct_codes=frozenset({bp.WITHHELD, NOT_PUBLISHED_CODE}),
    known_status="prenatal care status",
    # 0 of 0 (data-review-claude Fix 3, data-review-codex Fix 1, 2026-10-30).
    zero_of_zero=True,
)
KEY_METRIC = SETTING.pct_col
COUNT = SETTING.count_col
BIRTHS = bp.BIRTHS
MEASURE = SETTING.category_col
MEASURES = SETTING.values

# =============================================================================
# 2. Gold schema (from the setting)
# =============================================================================

NATURAL_KEYS = SETTING.natural_keys
METRIC_COLUMNS = SETTING.metric_columns
STANDARD_COLUMNS = SETTING.layout.standard_columns
TARGET_TYPES = SETTING.target_types

# =============================================================================
# 3. Pinned figures (a re-pull that moves one stops the run)
# =============================================================================

FULTON = "13121"
GLYNN = "13127"
CHATHAM = "13051"
RICHMOND = "13245"
pin = bp.state_pin
cpin = bp.county_pin

# Probe figures: Georgia's 2025 percents and Fulton's.
GEORGIA_2025 = {
    KOTELCHUCK: (0.2134, 25_255),
    LATE: (0.1285, 15_558),
    VISITS: (0.0920, 11_449),
}
FULTON_2025 = {
    KOTELCHUCK: (0.2160, 2_192),
    LATE: (0.1276, 1_300),
    VISITS: (0.1122, 1_221),
}
GEORGIA_BIRTHS_2025, FULTON_BIRTHS_2025 = 125_143, 10_932
GEORGIA_KOT = pin(
    2025,
    KOTELCHUCK,
    **{KEY_METRIC: 0.2134, COUNT: 25_255, BIRTHS: GEORGIA_BIRTHS_2025},
)
# The race and payer gaps the description quotes (2025, Kotelchuck).
BLACK_KOT = pin(
    2025, KOTELCHUCK, demographic="black", **{KEY_METRIC: 0.2754, COUNT: 9_954}
)
WHITE_KOT = pin(
    2025, KOTELCHUCK, demographic="white", **{KEY_METRIC: 0.1428, COUNT: 7_216}
)
MEDICAID_KOT = pin(
    2025, KOTELCHUCK, payer="medicaid", **{KEY_METRIC: 0.2714, COUNT: 12_854}
)
PRIVATE_KOT = pin(
    2025, KOTELCHUCK, payer="private_insurance", **{KEY_METRIC: 0.1419, COUNT: 7_675}
)
# Decision 7a: Georgia across the certificate change (2006, the last full
# year of the old certificate; 2007 visits only; 2015, the first year back).
GEORGIA_2006 = {KOTELCHUCK: 0.1316, LATE: 0.0409, VISITS: 0.0570}
GEORGIA_2007_VISITS = 0.0603
GEORGIA_2015 = {KOTELCHUCK: 0.1944, LATE: 0.0573, VISITS: 0.0768}
# Decision 7b: Georgia's late_or_no_care and Kotelchuck percents, and the
# births of unknown timing late_or_no_care leaves out (GEORGIA_LEFT_OUT).
LATE_BREAK = {2015: 0.0573, 2016: 0.0880, 2017: 0.0560, 2018: 0.0561, 2019: 0.0950}
KOT_ACROSS_LATE_BREAK = {
    2015: 0.1944,
    2016: 0.1916,
    2017: 0.1896,
    2018: 0.1958,
    2019: 0.1900,
}
# Decision 7d: Georgia's 2024 rise in every measure.
GEORGIA_2023 = {KOTELCHUCK: 0.1875, LATE: 0.0943, VISITS: 0.0827}
GEORGIA_2024 = {KOTELCHUCK: 0.2312, LATE: 0.1459, VISITS: 0.1076}
CHATHAM_VISITS = {2023: 0.1210, 2024: 0.2219, 2025: 0.1085}
RICHMOND_VISITS = {2023: 0.0583, 2024: 0.1715, 2025: 0.1764}
GLYNN_VISITS = {
    2015: 0.2229,
    2016: 0.3093,
    2017: 0.4113,
    2018: 0.3796,
    2019: 0.3921,
    2020: 0.4318,
    2021: 0.4124,
    2022: 0.1586,
    2023: 0.0596,
    2024: 0.0610,
    2025: 0.0518,
}
GLYNN_HIGH_YEARS = tuple(range(2015, 2022))
GLYNN_SETTLED_FROM = 2023
# Glynn has the highest Kotelchuck percent of any county with
# TOP_KOT_MIN_BIRTHS births in exactly these years (checked in facts).
TOP_KOT_MIN_BIRTHS = 200
GLYNN_TOP_KOT_YEARS = tuple(range(2016, 2022))
GLYNN_KOTELCHUCK = {2015: 0.3122, 2017: 0.4841, 2020: 0.4937, 2023: 0.1975}
# Decision 7c: late_or_no_care in the Tennessee-border counties
# (``_births.BORDER_COUNTIES``), (count, percent) on the all row.
BORDER_LATE_YEARS = (2024, 2025)
BORDER_LATE: dict[tuple[str, int], tuple[int, float]] = {
    ("13047", 2023): (39, 0.0730),
    ("13047", 2024): (623, 0.9230),
    ("13047", 2025): (642, 0.9386),
    ("13083", 2023): (14, 0.1129),
    ("13083", 2024): (123, 0.9609),
    ("13083", 2025): (139, 0.9586),
    ("13295", 2023): (50, 0.0936),
    ("13295", 2024): (670, 0.9103),
    ("13295", 2025): (672, 0.9069),
}
# Every county row (all breakdowns at 'all') with late_or_no_care above this
# is a border county in BORDER_LATE_YEARS (checked in facts), and each of
# theirs is above BORDER_LATE_FLOOR (the lead's "over 90%").
BORDER_LATE_FLAG = 0.5
BORDER_LATE_FLOOR = 0.9

PINS: list[dict] = [
    GEORGIA_KOT,
    BLACK_KOT,
    WHITE_KOT,
    MEDICAID_KOT,
    PRIVATE_KOT,
    *[
        pin(2025, m, **{KEY_METRIC: p, COUNT: n, BIRTHS: GEORGIA_BIRTHS_2025})
        for m, (p, n) in GEORGIA_2025.items()
    ],
    *[
        cpin(FULTON, 2025, m, **{KEY_METRIC: p, COUNT: n, BIRTHS: FULTON_BIRTHS_2025})
        for m, (p, n) in FULTON_2025.items()
    ],
    *[pin(2006, m, **{KEY_METRIC: p}) for m, p in GEORGIA_2006.items()],
    pin(TRANSITION_YEAR, VISITS, **{KEY_METRIC: GEORGIA_2007_VISITS, COUNT: 7_837}),
    *[pin(2015, m, **{KEY_METRIC: p}) for m, p in GEORGIA_2015.items()],
    *[pin(y, LATE, **{KEY_METRIC: p}) for y, p in LATE_BREAK.items()],
    *[pin(y, KOTELCHUCK, **{KEY_METRIC: p}) for y, p in KOT_ACROSS_LATE_BREAK.items()],
    *[pin(2023, m, **{KEY_METRIC: p}) for m, p in GEORGIA_2023.items()],
    *[pin(2024, m, **{KEY_METRIC: p}) for m, p in GEORGIA_2024.items()],
    *[cpin(CHATHAM, y, VISITS, **{KEY_METRIC: p}) for y, p in CHATHAM_VISITS.items()],
    *[cpin(RICHMOND, y, VISITS, **{KEY_METRIC: p}) for y, p in RICHMOND_VISITS.items()],
    *[cpin(GLYNN, y, VISITS, **{KEY_METRIC: p}) for y, p in GLYNN_VISITS.items()],
    *[
        cpin(GLYNN, y, KOTELCHUCK, **{KEY_METRIC: p})
        for y, p in GLYNN_KOTELCHUCK.items()
    ],
    *[
        cpin(fips, y, LATE, **{KEY_METRIC: p, COUNT: n})
        for (fips, y), (n, p) in BORDER_LATE.items()
    ],
    # Decision 1: no figure in the -4 years, births kept (Georgia, 2010).
    pin(2010, None, **{KEY_METRIC: None, COUNT: None, BIRTHS: 133_668}),
    pin(TRANSITION_YEAR, LATE, **{KEY_METRIC: None, COUNT: None}),
    pin(TRANSITION_YEAR, KOTELCHUCK, **{KEY_METRIC: None, COUNT: None}),
    pin(2000, KOTELCHUCK, **{KEY_METRIC: 0.0919, COUNT: 11_463, BIRTHS: 132_286}),
    *bh.RACE_BREAK_PINS,
]

# Decision 3: Georgia's births OASIS's denominator leaves out (its total row),
# some years pinned; every published year has some (checked).
GEORGIA_LEFT_OUT: dict[str, dict[int, int]] = {
    KOTELCHUCK: {2000: 7_490, 2006: 10_962, 2015: 19_260, 2025: 6_780},
    LATE: {
        2006: 7_412,
        2015: 19_045,
        2016: 6_444,
        2017: 7_932,
        2018: 9_024,
        2019: 3_188,
        2025: 4_027,
    },
    VISITS: {2006: 8_181, 2007: 20_874, 2015: 17_433, 2025: 676},
}
# A county row "leaves out over half its births" above this share (prose).
HALF = 0.5
# Percents of 100% (data-review-claude Fix 4): the most births with recorded
# care any of them rests on (at 100% the count is OASIS's denominator).
HUNDRED_MAX_BASE = 69

# =============================================================================
# 5. Facts quoted in the prose
# =============================================================================


def _totals(gold: pl.DataFrame) -> pl.DataFrame:
    return gold.filter(
        (pl.col("demographic") == "all")
        & (pl.col(bh.MOTHER_AGE_COL) == "all")
        & (pl.col(bp.PAYER_COL) == "all")
    )


def _blackout_expr() -> pl.Expr:
    cond = pl.lit(False)
    for m, years in BLACKOUT.items():
        cond = cond | ((pl.col(MEASURE) == m) & pl.col("year").is_in(list(years)))
    return cond


def check_blackout(
    gold: pl.DataFrame,
    codes: dict[str, int],
    missing: dict | None = None,
    race: dict | None = None,
) -> int:
    """Decision 1: count and percent are NULL exactly in OASIS's -4 years (on
    every row) and the count is published in every other year, but for the
    rows our masks NULLed (``missing`` and ``race``: their facts, once
    applied; the count goes with the percent); the -4 code tally is exactly
    those rows (race_unknown, our residual, carries no code). Returns the
    coded rows."""
    off = _blackout_expr()
    bad = gold.filter(
        off & (pl.col(COUNT).is_not_null() | pl.col(KEY_METRIC).is_not_null())
    )
    gone = gold.filter(~off & pl.col(COUNT).is_null())
    allowed = (
        0
        if missing is None
        else (
            missing["rows"]
            + missing.get("zero_of_zero_rows", 0)
            + missing["race_unknown_counts_nulled"]
        )
    ) + (0 if race is None else race["cells"][COUNT])
    if bad.height or gone.height != allowed:
        raise ValueError(
            f"OASIS's -4 years moved: {bad.head(5)}; {gone.height} counts NULL "
            f"outside them, our mask {allowed}"
        )
    coded = gold.filter(off & (pl.col("demographic") != rt.RACE_UNKNOWN)).height
    if codes.get(str(NOT_PUBLISHED_CODE), 0) != coded:
        raise ValueError(f"-4 codes {codes}, expected {coded} rows")
    return coded


def check_georgia_left_out(proof: bp.ProofTally) -> dict[str, dict[str, int]]:
    """Decision 3: Georgia's births left out of OASIS's denominator are the
    pinned figures in the pinned years, and some in every published year."""
    out = {}
    for m, pinned in GEORGIA_LEFT_OUT.items():
        seen = {int(y): n for y, n in proof.georgia_gap[m].items() if n}
        if set(seen) != set(PUBLISHED[m]):
            raise ValueError(f"{m}: Georgia leaves births out in {sorted(seen)}")
        moved = {y: seen.get(y) for y, n in pinned.items() if seen.get(y) != n}
        if moved:
            raise ValueError(f"{m}: Georgia's births left out moved: {moved}")
        out[m] = {str(y): seen[y] for y in sorted(seen)}
    return out


def unknown_facts(gold: pl.DataFrame, proof: bp.ProofTally) -> dict:
    """Decision 3's figures: Georgia's share of births left out (range over
    every measure and published year) and the county rows (all breakdowns at
    'all') leaving out over half their births."""
    state = _totals(gold).filter(pl.col("county_fips").is_null())
    births = dict(
        state.filter(pl.col(MEASURE) == KOTELCHUCK).select("year", BIRTHS).iter_rows()
    )
    shares = [
        (n / births[int(y)], m, int(y))
        for m, per in proof.georgia_gap.items()
        for y, n in per.items()
    ]
    low, high = min(shares), max(shares)
    county = _totals(gold).filter(
        pl.col("county_fips").is_not_null() & (pl.col(KEY_METRIC) > 0)
    )
    left_out = 1 - (pl.col(COUNT) / pl.col(KEY_METRIC)) / pl.col(BIRTHS)
    over_half = county.filter(left_out > HALF)
    every_row = gold.filter(
        (pl.col(KEY_METRIC) > 0) & (pl.col(BIRTHS) > 0) & (left_out > HALF)
    )
    return {
        "georgia_share_min": {
            "share": round(low[0], 4),
            "measure": low[1],
            "year": low[2],
        },
        "georgia_share_max": {
            "share": round(high[0], 4),
            "measure": high[1],
            "year": high[2],
        },
        "georgia_points_max": round(max(proof.georgia_points.values()), 4),
        "georgia_points_max_measure": max(
            proof.georgia_points, key=proof.georgia_points.get
        ),
        "group_points_max": round(max(proof.max_gap_points.values()), 4),
        "county_rows_over_half_left_out": over_half.height,
        "county_rows_over_half_by_measure": dict(
            sorted(over_half.group_by(MEASURE).len().iter_rows())
        ),
        "rows_over_half_left_out": every_row.height,
    }


def late_break_facts(gold: pl.DataFrame, proof: bp.ProofTally) -> dict:
    """Decision 7b, checked: Georgia's late_or_no_care percent jumps over 2.5
    points in 2016 and 2019 and falls back in 2017, while the Kotelchuck
    percent moves under 1 point in each of those years, and late_or_no_care
    leaves out far fewer births of unknown timing in the jump years."""
    state = _totals(gold).filter(pl.col("county_fips").is_null())
    late = dict(
        state.filter(pl.col(MEASURE) == LATE).select("year", KEY_METRIC).iter_rows()
    )
    kot = dict(
        state.filter(pl.col(MEASURE) == KOTELCHUCK)
        .select("year", KEY_METRIC)
        .iter_rows()
    )
    gap = {int(y): n for y, n in proof.georgia_gap[LATE].items()}
    for prev, year, sign in ((2015, 2016, 1), (2016, 2017, -1), (2018, 2019, 1)):
        if (
            sign * (late[year] - late[prev]) < 0.025
            or abs(kot[year] - kot[prev]) > 0.01
        ):
            raise ValueError(
                f"late_or_no_care break {prev}->{year} moved: {late}, {kot}"
            )
        if sign * (gap[prev] - gap[year]) <= 0:
            raise ValueError(f"late_or_no_care unknowns {prev}->{year} moved: {gap}")
    # Unrounded: the prose formats them once (data-review-claude Fix 2).
    return {
        "late": {str(y): late[y] for y in LATE_BREAK},
        "kotelchuck": {str(y): kot[y] for y in LATE_BREAK},
        "late_unknown_timing": {str(y): gap[y] for y in LATE_BREAK},
    }


def _county_series(gold: pl.DataFrame, fips: str | None, measure: str) -> dict:
    """{year: percent} on the place's totals row (Georgia when ``fips`` is
    None), unrounded, so the prose rounds each figure once."""
    rows = _totals(gold).filter(
        (pl.col(MEASURE) == measure)
        & (
            pl.col("county_fips").is_null()
            if fips is None
            else pl.col("county_fips") == fips
        )
    )
    return dict(rows.select("year", KEY_METRIC).iter_rows())


def prose_series(gold: pl.DataFrame) -> dict:
    """The published percents the prose quotes, read from gold (the pins
    check them to 4 decimals; data-review-claude Fix 2)."""
    out: dict[str, dict[str, dict[str, float | None]]] = {
        "georgia": {
            m: {str(y): p for y, p in _county_series(gold, None, m).items()}
            for m in MEASURES
        }
    }
    for fips in (CHATHAM, RICHMOND):
        out[fips] = {
            VISITS: {str(y): p for y, p in _county_series(gold, fips, VISITS).items()}
        }
    return out


def border_facts(gold: pl.DataFrame) -> dict:
    """Decision 7c, checked: the county rows with late_or_no_care above
    BORDER_LATE_FLAG are exactly the three border counties in
    BORDER_LATE_YEARS, and in each of those years their Kotelchuck percents
    are the three highest of any county (data-review-claude Fix 1); returns
    the share of their births with a Kotelchuck status (OASIS's implied
    denominator / births) in those years."""
    county = _totals(gold).filter(pl.col("county_fips").is_not_null())
    flagged = county.filter(
        (pl.col(MEASURE) == LATE) & (pl.col(KEY_METRIC) > BORDER_LATE_FLAG)
    )
    want = {(f, y) for f in bh.BORDER_COUNTIES for y in BORDER_LATE_YEARS}
    if set(flagged.select("county_fips", "year").iter_rows()) != want:
        raise ValueError(f"late_or_no_care above {BORDER_LATE_FLAG} moved: {flagged}")
    kot = county.filter(
        (pl.col(MEASURE) == KOTELCHUCK)
        & pl.col("county_fips").is_in(list(bh.BORDER_COUNTIES))
        & pl.col("year").is_in(BORDER_LATE_YEARS)
    ).with_columns(known=(pl.col(COUNT) / pl.col(KEY_METRIC)) / pl.col(BIRTHS))
    for year in BORDER_LATE_YEARS:
        top3 = (
            county.filter((pl.col(MEASURE) == KOTELCHUCK) & (pl.col("year") == year))
            .sort(KEY_METRIC, descending=True, nulls_last=True)
            .head(3)
        )
        if set(top3["county_fips"]) != set(bh.BORDER_COUNTIES):
            raise ValueError(f"{year}: the top Kotelchuck counties moved: {top3}")
    late = [v[1] for k, v in BORDER_LATE.items() if k[1] in BORDER_LATE_YEARS]
    if min(late) <= BORDER_LATE_FLOOR:
        raise ValueError(f"border late_or_no_care below {BORDER_LATE_FLOOR}: {late}")
    before = [v[1] for k, v in BORDER_LATE.items() if k[1] < BORDER_LATE_YEARS[0]]
    return {
        "late_min": min(late),
        "late_max": max(late),
        "late_2023_min": min(before),
        "late_2023_max": max(before),
        "kotelchuck_known_min": round(float(kot["known"].min()), 4),
        "kotelchuck_known_max": round(float(kot["known"].max()), 4),
    }


def glynn_facts(gold: pl.DataFrame) -> dict:
    """Decision 7d's Glynn figures, from gold (the visits series is pinned),
    checked: in GLYNN_HIGH_YEARS its fewer_than_5_visits percent is over three
    times, and its Kotelchuck percent over 5 points above, every year from
    GLYNN_SETTLED_FROM; it is the top Kotelchuck county (100+ births) in
    GLYNN_TOP_KOT_YEARS among counties with TOP_KOT_MIN_BIRTHS births
    (data-review-claude Fix 1)."""
    series = {m: _county_series(gold, GLYNN, m) for m in MEASURES}

    def split(m: str) -> tuple[list[float], list[float]]:
        high = [series[m][y] for y in GLYNN_HIGH_YEARS]
        low = [p for y, p in series[m].items() if y >= GLYNN_SETTLED_FROM]
        return high, low

    (v_high, v_low), (k_high, k_low) = split(VISITS), split(KOTELCHUCK)
    if min(v_high) <= 3 * max(v_low) or min(k_high) <= max(k_low) + 0.05:
        raise ValueError(f"Glynn's prenatal care series moved: {series}")
    county = _totals(gold).filter(
        pl.col("county_fips").is_not_null()
        & (pl.col(MEASURE) == KOTELCHUCK)
        & (pl.col(BIRTHS) >= TOP_KOT_MIN_BIRTHS)
    )
    top = {
        y: g.sort(KEY_METRIC, descending=True, nulls_last=True)["county_fips"][0]
        for (y,), g in county.group_by("year")
    }
    top_years = tuple(sorted(y for y, fips in top.items() if fips == GLYNN))
    if top_years != GLYNN_TOP_KOT_YEARS:
        raise ValueError(f"Glynn tops the Kotelchuck ranking in {top_years}")
    late = [series[LATE][y] for y in GLYNN_HIGH_YEARS]
    return {
        "visits_high_min": min(v_high),
        "visits_high_max": max(v_high),
        "visits_low_min": min(v_low),
        "visits_low_max": max(v_low),
        "kot_high_min": min(k_high),
        "kot_high_max": max(k_high),
        "kot_low_min": min(k_low),
        "kot_low_max": max(k_low),
        "late_high_years_min": min(late),
        "late_high_years_max": max(late),
    }


def hundred_percent_facts(gold: pl.DataFrame) -> dict:
    """Percents of 100% (data-review-claude Fix 4): how many rows and the
    most births with recorded care any of them rests on (at 100% OASIS's
    denominator is the count itself); stop unless that is HUNDRED_MAX_BASE
    (pinned)."""
    full = gold.filter(pl.col(KEY_METRIC) == 1.0)
    base = int(full[COUNT].max())
    if base != HUNDRED_MAX_BASE:
        raise ValueError(f"a 100% percent rests on {base} births: {full.head(5)}")
    return {
        "rows": full.height,
        "max_base": base,
        "rows_over_10_births": full.filter(pl.col(BIRTHS) > 10).height,
    }


def facts(
    gold: pl.DataFrame,
    manifest: TransformManifest,
    proof: bp.ProofTally,
    codes: dict[str, int],
) -> dict:
    """Data-derived figures of OASIS's published values (before our masks:
    the pins, the denominators, the breaks), checked. The figures the prose
    quotes from rows a mask may NULL are taken again on the served gold
    (``masked_facts``; data-review-claude Fix 2)."""
    bp.assert_pins(gold, PINS, SETTING)
    left_out = check_georgia_left_out(proof)
    coded = check_blackout(gold, codes)
    eras = bp.check_payer_eras(gold, SETTING)
    manifest.add_note("payer_recording_eras", eras)
    # The no-births mask: the manifest's cells are exactly the gold rows with
    # no births that would otherwise carry OASIS's 0 (race_unknown has no
    # percent at all; the -4 years have none either).
    masked = bp.no_births_masked(manifest, SETTING)
    gaps = bp.gap_facts(gold, SETTING)
    unmasked = gold.filter(
        (pl.col(BIRTHS) == 0)
        & (pl.col("demographic") != rt.RACE_UNKNOWN)
        & ~_blackout_expr()
    ).height
    if masked != unmasked:
        raise ValueError(f"no-births mask: manifest {masked}, gold {unmasked}")
    out = {
        **gaps,
        "no_births_masked": masked,
        "not_published_rows": coded,
        "georgia_births_left_out": left_out,
        "unknown": unknown_facts(gold, proof),
        "late_break": late_break_facts(gold, proof),
        "border": border_facts(gold),
        "glynn": glynn_facts(gold),
        "series": prose_series(gold),
        **bp.race_break_facts(gold, SETTING),
    }
    return out


def served_withheld_share(gold: pl.DataFrame) -> dict:
    """Rows with births and a published year (not the -4 years, not
    race_unknown) without a percent, on the served gold (OASIS's withholding
    and our masks; data-review-claude Fix 1)."""
    published = gold.filter(
        (pl.col(BIRTHS) > 0)
        & (pl.col("demographic") != rt.RACE_UNKNOWN)
        & ~_blackout_expr()
    )
    return {
        "published_rows_with_births": published.height,
        "published_withheld_share": round(
            published[KEY_METRIC].null_count() / published.height, 4
        ),
    }


def served_gap(gold: pl.DataFrame) -> dict:
    """The widest gap between OASIS's percent and count / births on the served
    rows (data-review-claude Fix 3, 2026-10-30 round 2: the 20%-missing mask
    NULLs the rows OASIS publishes with wider gaps, so the prose quotes this,
    not the proof's pre-mask maximum)."""
    rows = gold.filter(
        pl.col(KEY_METRIC).is_not_null()
        & pl.col(COUNT).is_not_null()
        & (pl.col(BIRTHS) > 0)
    ).with_columns(_gap=(pl.col(KEY_METRIC) - pl.col(COUNT) / pl.col(BIRTHS)) * 100)
    top = rows.sort("_gap", descending=True).row(0, named=True)
    return {
        "served_group_points_max": round(top["_gap"], 4),
        "served_group_points_max_row": {
            k: top[k]
            for k in ("year", "county_fips", bh.MOTHER_AGE_COL, MEASURE, BIRTHS)
        },
    }


def served_quotes(gold: pl.DataFrame) -> dict:
    """The county figures the recording prose quotes, on the served gold
    (data-review-claude Fix 2): the border counties' late care in 2023 and
    Glynn's late care in its high years, with the years our masks NULL;
    Glynn's visits and Kotelchuck ranges, Chatham's and Richmond's visits
    must all be served (stop otherwise)."""
    county = _totals(gold).filter(pl.col("county_fips").is_not_null())

    def series(fips: str, measure: str, years) -> dict[int, float | None]:
        rows = county.filter(
            (pl.col("county_fips") == fips)
            & (pl.col(MEASURE) == measure)
            & pl.col("year").is_in(list(years))
        )
        return dict(rows.select("year", KEY_METRIC).iter_rows())

    border_2023 = {
        fips: series(fips, LATE, [2023])[2023] for fips in bh.BORDER_COUNTIES
    }
    glynn_late = series(GLYNN, LATE, GLYNN_HIGH_YEARS)
    must = {
        "glynn visits": series(GLYNN, VISITS, GLYNN_VISITS),
        "glynn kotelchuck": series(GLYNN, KOTELCHUCK, range(2015, 2026)),
        "chatham visits": series(CHATHAM, VISITS, CHATHAM_VISITS),
        "richmond visits": series(RICHMOND, VISITS, RICHMOND_VISITS),
    }
    gone = {k: [y for y, v in d.items() if v is None] for k, d in must.items()}
    if any(gone.values()):
        raise ValueError(f"quoted county figures masked: {gone}; reword the prose")
    served = [v for v in border_2023.values() if v is not None]
    late = {y: v for y, v in glynn_late.items() if v is not None}
    return {
        "border_late_2023": {f: v for f, v in border_2023.items()},
        "border_late_2023_served_min": min(served),
        "border_late_2023_served_max": max(served),
        "border_late_2023_masked": [
            bh.BORDER_COUNTIES[f] for f, v in border_2023.items() if v is None
        ],
        "glynn_late_served_min": min(late.values()),
        "glynn_late_served_max": max(late.values()),
        "glynn_late_masked_years": sorted(
            y for y, v in glynn_late.items() if v is None
        ),
    }


def masked_facts(
    gold: pl.DataFrame,
    manifest: TransformManifest,
    codes: dict[str, int],
    pre: dict,
    missing: dict,
    race: dict,
    no_known: dict[str, int],
) -> dict:
    """The served (masked) gold's figures: the -4 years again with the masks'
    NULLs, the border counties' Kotelchuck rows masked (decision 7c), the
    quoted county figures, the withheld share, the 100% percents left; the
    whole set on the manifest."""
    check_blackout(gold, codes, missing, race)
    border = _totals(gold).filter(
        pl.col("county_fips").is_in(list(bh.BORDER_COUNTIES))
        & pl.col("year").is_in(BORDER_LATE_YEARS)
        & (pl.col(MEASURE) == KOTELCHUCK)
    )
    if border[KEY_METRIC].null_count() != border.height:
        raise ValueError(f"border Kotelchuck rows not masked: {border}")
    if missing.get("zero_of_zero_rows") != sum(no_known.values()):
        raise ValueError(
            f"0-of-0 rows: {sum(no_known.values())} percents NULLed, "
            f"{missing.get('zero_of_zero_rows')} counts; the prose says both"
        )
    out = {
        **pre,
        **bp.gap_facts(gold, SETTING),
        **served_withheld_share(gold),
        **served_gap(gold),
        "served": served_quotes(gold),
        "missing": missing,
        "race_mask": race,
        "no_known_status_masked": sum(no_known.values()),
        "no_known_status_masked_by_breakdown": no_known,
        "hundred_percent": hundred_percent_facts(gold),
    }
    manifest.add_note("prose_facts", out)
    return out


# =============================================================================
# 6. Contract prose
# =============================================================================

TITLE = "Prenatal Care (Inadequate, Late or No Care, Few Visits)"
SUMMARY = (
    "Percent of live births with inadequate prenatal care (Kotelchuck index), "
    "late or no care, or fewer than 5 visits, by the mother's race and age and "
    f"the payer, Georgia and its counties, {YEARS_TEXT} (DPH OASIS)."
)


def _pct(x: float, places: int = 1) -> str:
    return f"{x * 100:.{places}f}%"


def _span(years: Sequence[int]) -> str:
    return f"{years[0]}-{years[-1]}"


def _span_pct(lo: float, hi: float) -> str:
    return _pct(lo) if round(lo, 3) == round(hi, 3) else f"{_pct(lo)}-{_pct(hi)}"


def description_text() -> str:
    ga, black, white = GEORGIA_KOT, BLACK_KOT, WHITE_KOT
    medicaid, private = MEDICAID_KOT, PRIVATE_KOT
    return (
        "Prenatal care of births to Georgia-resident mothers, by the mother's "
        f"county of residence, Georgia and each of its 159 counties, {YEARS_TEXT}: "
        "inadequate care on the Kotelchuck index (month care began, number of "
        "visits and gestational age), care beginning after the second trimester "
        "or none, and fewer than 5 visits; overall, by the mother's race and "
        "ethnicity, by the mother's age and by the payer for the delivery (never "
        "crossed), from Georgia DPH's OASIS. Key metric: OASIS's percent of the "
        "group's births with the measure among births whose care is recorded, as "
        "a proportion, with the births with the measure and all births beside it. "
        f"OASIS publishes no figure for {_span(NO_FIGURES)} (nor for late or no "
        f"care and the Kotelchuck index in {TRANSITION_YEAR}). Georgia "
        f"{EXPECTED_YEARS[-1]}: {_pct(ga[KEY_METRIC], 2)} of births had inadequate "
        f"care ({ga[COUNT]:,}); {_pct(black[KEY_METRIC])} for black mothers and "
        f"{_pct(white[KEY_METRIC])} for white mothers; "
        f"{_pct(medicaid[KEY_METRIC])} of Medicaid-paid births and "
        f"{_pct(private[KEY_METRIC])} of privately insured ones. Use it for "
        "prenatal care by county, race, mother's age or payer, and over time "
        f"within {_span(OLD_CERTIFICATE)} ({TRANSITION_YEAR}: visits only, mixed "
        f"certificates) or from {COMPARABLE_FROM}. The births "
        "topic counts the same births (its num_births equals this topic's, "
        "NULLs included); "
        "birth outcomes, tobacco use, breastfeeding and infant deaths are other "
        "topics."
    )


def lead_text(f: dict) -> str:
    """The opening Data Talk reads (cut at the last full stop before 500): it
    names every recording artifact that tops a county ranking
    (data-review-claude Fix 1)."""
    b = f["border"]
    known = f"{b['kotelchuck_known_min'] * 100:.0f}-{b['kotelchuck_known_max']:.0%}"
    return (
        "OASIS's percent of births with inadequate prenatal care (Kotelchuck), "
        "late or no care, or under 5 visits, among births with care recorded "
        f"(not {BIRTHS}). The measures overlap: never add them. None published "
        f"{_span(NO_FIGURES)} ({TRANSITION_YEAR}: visits only); never compare "
        f"{OLD_CERTIFICATE[0]}-{TRANSITION_YEAR} with {_span(REVISED)} (new birth "
        "certificate). Artifacts (our reading): late or no care jumps in 2016 and "
        "2019; Catoosa, "
        f"Dade and Walker {_span(BORDER_LATE_YEARS)} (late over "
        f"{BORDER_LATE_FLOOR:.0%}; Kotelchuck known for {known}, masked); Glynn "
        f"{_span(GLYNN_HIGH_YEARS)} (visits, Kotelchuck)."
    )


def certificate_sentence(f: dict) -> str:
    ga = f["series"]["georgia"]
    old = {m: ga[m]["2006"] for m in MEASURES}
    new = {m: ga[m][str(COMPARABLE_FROM)] for m in MEASURES}
    return (
        f"The certificate change: OASIS reports too many records missing (its "
        f"code -4: over 20% of the year's records lack the field) for every "
        f"measure in {_span(NO_FIGURES)} and for late or no care and the "
        f"Kotelchuck index in {TRANSITION_YEAR}, the year the revised (2003) "
        "birth certificate came in, which records the date of the first prenatal "
        "visit instead of the month care began; num_births is kept on those rows. "
        f"Georgia's percents were {_pct(old[KOTELCHUCK])} inadequate (Kotelchuck), "
        f"{_pct(old[LATE])} late or no care and {_pct(old[VISITS])} under 5 visits "
        f"in 2006, and {_pct(new[KOTELCHUCK])}, {_pct(new[LATE])} and "
        f"{_pct(new[VISITS])} in {COMPARABLE_FROM}: the two series are not "
        f"comparable ({TRANSITION_YEAR}'s visits figure mixes both certificates)."
    )


def denominator_sentence(f: dict) -> str:
    u = f["unknown"]
    lo, hi = u["georgia_share_min"], u["georgia_share_max"]
    return (
        "The denominator: OASIS divides by the group's births whose prenatal care "
        "is recorded for the measure (its definitions exclude unknown values), "
        f"never by {BIRTHS}, and every published year leaves some out: Georgia "
        f"{lo['share']:.1%} ({lo['measure']}, {lo['year']}) to {hi['share']:.1%} "
        f"({hi['measure']}, {hi['year']}) of its births, so the percent runs up to "
        f"{u['georgia_points_max']:.2f} percentage points above {COUNT} / {BIRTHS} "
        f"for Georgia and up to {f['served_group_points_max']:.0f} points in small "
        "groups (on the rows served: our 20% mask, below, NULLs those with wider "
        "gaps). "
        f"{u['county_rows_over_half_left_out']} county rows (all breakdowns at "
        "'all') leave out over half their births (masked, below). OASIS does not "
        "publish the denominator, so there is no exact pooled figure."
    )


def _masked_note(names: list) -> str:
    return f"; {_and(names)} NULL here, over 20% unknown timing" if names else ""


def _and(items: list) -> str:
    items = [str(i) for i in items]
    return ", ".join(items[:-1]) + f" and {items[-1]}" if len(items) > 1 else items[0]


def recording_sentence(f: dict) -> str:
    lb, b, gl, sv = f["late_break"], f["border"], f["glynn"], f["served"]
    border_2023_max = sv["border_late_2023_served_max"]
    late, kot, unk = lb["late"], lb["kotelchuck"], lb["late_unknown_timing"]
    ga, ch, ri = f["series"]["georgia"], f["series"][CHATHAM], f["series"][RICHMOND]
    return (
        "Recording breaks (our reading; caveated, not masked): Georgia's late or "
        f"no care percent was {_pct(late['2015'])} in 2015, {_pct(late['2016'])} "
        f"in 2016, {_pct(late['2017'])} in 2017, {_pct(late['2018'])} in 2018 and "
        f"{_pct(late['2019'])} in 2019, while the Kotelchuck percent held at "
        f"{_pct(min(kot.values()))}-{_pct(max(kot.values()))}, and in the jump "
        "years far fewer births had unknown timing (Georgia: "
        f"{unk['2015']:,} in 2015, {unk['2016']:,} in 2016; {unk['2018']:,} in "
        f"2018, {unk['2019']:,} in 2019): records with no recorded start of care "
        "were probably counted as no care in some years and as unknown in others. "
        f"In Catoosa, Dade and Walker late or no care is {_pct(b['late_min'])}-"
        f"{_pct(b['late_max'])} in {_span(BORDER_LATE_YEARS)} "
        f"({_span_pct(sv['border_late_2023_served_min'], border_2023_max)} "
        f"in 2023{_masked_note(sv['border_late_2023_masked'])}), while "
        "OASIS has a Kotelchuck status for only "
        f"{b['kotelchuck_known_min']:.0%}-{b['kotelchuck_known_max']:.0%} of their "
        "births (probably records of births in Tennessee hospitals), so OASIS's "
        "Kotelchuck percents for them, the highest of any county in those years, "
        "rest on a handful of births: NULL here (our 20% mask, below). In Glynn "
        f"in {_span(GLYNN_HIGH_YEARS)} the under-5-"
        f"visits percent is {_pct(gl['visits_high_min'])}-"
        f"{_pct(gl['visits_high_max'])} and the Kotelchuck percent "
        f"{_pct(gl['kot_high_min'])}-{_pct(gl['kot_high_max'])} (from "
        f"{GLYNN_SETTLED_FROM}: {_pct(gl['visits_low_min'])}-"
        f"{_pct(gl['visits_low_max'])} and {_pct(gl['kot_low_min'])}-"
        f"{_pct(gl['kot_low_max'])}), the highest Kotelchuck percent of any county "
        f"with {TOP_KOT_MIN_BIRTHS}+ births in {_span(GLYNN_TOP_KOT_YEARS)}, and its "
        f"late or no care is {_pct(sv['glynn_late_served_min'])}-"
        f"{_pct(sv['glynn_late_served_max'])} where served"
        + (
            f" (NULL in {_and(sv['glynn_late_masked_years'])}: over 20% of its "
            "births of unknown timing, OASIS's own figures as low as "
            f"{_pct(gl['late_high_years_min'])})"
            if sv["glynn_late_masked_years"]
            else ""
        )
        + ". In 2024 every measure rises statewide "
        f"(Kotelchuck {_pct(ga[KOTELCHUCK]['2023'])} to "
        f"{_pct(ga[KOTELCHUCK]['2024'])}, under 5 visits "
        f"{_pct(ga[VISITS]['2023'])} to {_pct(ga[VISITS]['2024'])}), led by a few "
        "counties (Chatham's under-5-visits percent "
        f"{_pct(ch[VISITS]['2023'])}, {_pct(ch[VISITS]['2024'])} and "
        f"{_pct(ch[VISITS]['2025'])} in 2023-2025; Richmond's "
        f"{_pct(ri[VISITS]['2023'])} to {_pct(ri[VISITS]['2024'])}): check a "
        "county's own series before comparing years."
    )


def hundred_sentence(f: dict) -> str:
    """data-review-claude Fix 4: where percents of 100% come from."""
    h = f["hundred_percent"]
    return (
        f"Percents of 100% ({h['rows']} rows) all rest on few births with "
        f"recorded care (at most {h['max_base']}): small groups, and groups where "
        "OASIS has the care status of only a few births (the border counties in "
        f"{_span(BORDER_LATE_YEARS)}); preserved as published."
    )


def zero_sentence(f: dict) -> str:
    """The 0-of-0 mask in prose (data-review-claude Fix 3)."""
    return (
        "OASIS shows 0% wherever a group has births but none with the measure, "
        "even when none had a known care status. Where OASIS's other rows prove "
        "that none had (the place's births of known status are all in the "
        "breakdown's other groups), the percent and its count are NULL: 0 of 0 "
        "is undefined, and every one of those births is of unknown status "
        f"(our masks, {f['no_known_status_masked']:,} rows, most of them payers)."
    )


def limitations_text(f: dict) -> str:
    """Topic sentences first: Data Talk reads the start (a 500-character cut)."""
    return (
        f"{lead_text(f)} {bh.SCOPE_SENTENCE} {certificate_sentence(f)} "
        f"{denominator_sentence(f)} {recording_sentence(f)} "
        f"{bp.percent_sentence(SETTING)} "
        f"{bp.one_way_sentence(SETTING)} {bp.SUPPRESSION_SENTENCE} "
        f"{f['published_withheld_share']:.0%} of rows with births and a published "
        "year have no percent (withheld on 1-4 births, or NULLed by our masks), "
        "mostly small counties and groups. "
        f"{bp.NO_BIRTHS_SENTENCE} That covers {f['no_births_masked']:,} rows over "
        "all measures, mostly small race and age groups and payers. "
        f"{zero_sentence(f)} "
        f"{bp.missing_sentence(f['missing'])} Georgia's own unknown-payer rows "
        f"are among them every year from {COMPARABLE_FROM}. "
        f"{bh.race_break_prose(f)} {bp.race_mask_sentence(f['race_mask'])} "
        f"{bp.RACE_SENTENCE} {bp.mother_age_sentence(f['missing'])} "
        f"{bp.PAYER_ERA_SENTENCE} With "
        f"nothing published {_span(NO_FIGURES)}, race groups and payers compare "
        f"from {COMPARABLE_FROM}. {hundred_sentence(f)} {EXPECTED_YEARS[-1]}, the "
        f"newest year, was added to OASIS on {bh.NEWEST_YEAR_ADDED}; OASIS marks "
        "no year provisional. "
        f"{bp.add_up_sentence(SETTING, f['missing'], f['race_mask'])} "
        f"{bp.SES_SENTENCE} tract_geoid is always NULL."
    )


USAGE = (
    f"Pin one {MEASURE} (there is no total; {KOTELCHUCK}, the Kotelchuck index, "
    "is the headline and the steadiest series), then demographic = 'all', "
    "mother_age = 'all' and payer = 'all' for totals; the three breakdowns are "
    "never crossed, so filter one and leave the others at 'all'. Compare places, "
    f"groups or years with {KEY_METRIC}, and years only within "
    f"{_span(OLD_CERTIFICATE)} ({TRANSITION_YEAR}: visits only, mixed "
    f"certificates) or from {COMPARABLE_FROM} (nothing is published "
    f"{_span(NO_FIGURES)}; the birth certificate changed in {TRANSITION_YEAR}); "
    f"trend {LATE} with care (recording jumps in 2016 and 2019). Never average "
    f"percents and never divide {COUNT} by {BIRTHS}: OASIS's denominator, the "
    "births whose care is recorded, is not published, so places or years "
    f"cannot be pooled exactly. Never add {COUNT} or {BIRTHS} across {MEASURE} "
    "values. Read directly with DuckDB over Parquet."
)


def measure_column() -> dict:
    return {
        "name": MEASURE,
        "type": "string",
        "nullable": False,
        "example": KOTELCHUCK,
        # Authored, in headline order: no total, so consumers pick one value;
        # the Kotelchuck index is the steadiest series (decision 7).
        "validValues": MEASURES,
        "short_description": (
            "Prenatal care measure (inadequate, late or none, < 5 visits)"
        ),
        "description": (
            f"The prenatal care measure: {KOTELCHUCK} (inadequate care on the "
            "Kotelchuck, or APNCU, index: care began after the fourth month or "
            "fewer than half the visits ACOG's schedule expects for the "
            f"gestational age), {LATE} (care began after the second trimester, "
            f"or no care) and {VISITS} (fewer than 5 prenatal care visits). The "
            "measures overlap (a birth with no care counts in all three) and have "
            f"no total: never add them. Definitions: {bh.DEFINITIONS_URL}."
        ),
    }


def percent_column(f: dict, codes: dict[str, int]) -> dict:
    """The helper's key-metric column (no components), with the denominator
    and OASIS's -4 years worded for this topic."""
    ga = GEORGIA_KOT
    u = f["unknown"]
    out = bp.percent_column(
        SETTING,
        label="Percent of Births",
        short="Share of births with the care measure (inadequate, late, few visits)",
        what="",
        codes=codes,
        masked=f["no_births_masked"],
        components=False,
        example="",
    )
    out["description"] = (
        "OASIS's percent of the group's live births with the prenatal care "
        "measure, as a proportion. OASIS divides by the group's births whose care "
        "is recorded for that measure (records with unknown values are excluded, "
        f"its definitions), not by {BIRTHS}: the percent is at least {COUNT} / "
        f"{BIRTHS}, by up to {u['georgia_points_max']:.2f} percentage points for "
        "Georgia and more in small groups (limitations). A mother's age group, "
        "race group or payer divides by its own births with recorded care. Never "
        f"average percents across rows. Georgia {ga['year']}, {KOTELCHUCK}: "
        f"{ga[KEY_METRIC]} ({ga[COUNT]:,} births with inadequate care)."
    )
    withheld = codes.get(str(bp.WITHHELD), 0)
    not_published = codes.get(str(NOT_PUBLISHED_CODE), 0)
    out["null_meaning"] = (
        f"OASIS publishes no figure in {_span(NO_FIGURES)}, nor for {LATE} and "
        f"{KOTELCHUCK} in {TRANSITION_YEAR} (code -4: too many records missing "
        f"the prenatal care field, over 20%; {COUNT} is NULL too; "
        f"{not_published:,} rows); it withholds the percent on 1-4 births with "
        f"the measure (code -5, {withheld:,} rows); where the group had no births "
        f"at all in the place ({BIRTHS} 0), OASIS shows 0 but a percent of no "
        f"births is undefined (our mask, {f['no_births_masked']:,} rows); where "
        "OASIS's other rows prove none of the group's births had a known care "
        "status, OASIS shows 0 but 0 of 0 is undefined (our mask, "
        f"{f['no_known_status_masked']:,} rows; the count is NULL too); "
        f"{bp.missing_null_meaning(f['missing'], clause=True)}"
        f"{bp.race_mask_null_meaning(f['race_mask'])} {bp.RACE_UNKNOWN_NO_PERCENT} "
        "Never recompute a withheld percent from the counts."
    )
    return out


def count_column(f: dict) -> dict:
    missing_meaning = bp.missing_null_meaning(f["missing"])
    out = bp.count_column(
        SETTING,
        "Live births with the prenatal care measure to mothers resident in the "
        "place, in the group (inadequate Kotelchuck care, late or no care, or "
        "fewer than 5 visits); the measures overlap, never sum across them. NULL "
        f"in OASIS's -4 years ({_span(NO_FIGURES)}; {LATE} and {KOTELCHUCK} also "
        f"{TRANSITION_YEAR}).",
        numerator=False,
    )
    out["null_meaning"] = (
        f"OASIS publishes no count in its -4 years ({_span(NO_FIGURES)}; {LATE} "
        f"and {KOTELCHUCK} also {TRANSITION_YEAR}). {missing_meaning}"
        f"{bp.zero_of_zero_clause(f['missing'])} "
        "race_unknown's count (all minus the race groups) is NULL where the all "
        "row's or a race group's is under these masks."
        f"{bp.race_mask_null_meaning(f['race_mask'])}"
    )
    return out


def births_column(f: dict) -> dict:
    out = bp.births_column(
        SETTING,
        denominator=False,
        also="the births topic's num_births (its demographic and mother_age rows)",
        race=f["race_mask"],
    )
    out["description"] = (
        "Every live birth to mothers resident in the place, in the group "
        f"(OASIS's Births), repeated on every {MEASURE} row, so never sum it "
        f"across {MEASURE} values. Not the percent's denominator: OASIS leaves "
        "out births whose prenatal care is unknown. Published every year, the "
        "-4 years included. The same figures as the births topic's num_births "
        "(its demographic and mother_age rows) and birth_outcomes' num_births, "
        "NULL on the same race-group rows (our race mask). race_unknown is our "
        "subtraction."
    )
    return out


def payer_column(f: dict) -> dict:
    out = bp.payer_column(SETTING, f["missing"])
    old = "A payer's percent divides by that payer's own births of known "
    if old not in out["description"]:
        raise ValueError("the helper's payer description changed; reword it here")
    out["description"] += (
        f" With nothing published {_span(NO_FIGURES)}, payers compare from "
        f"{COMPARABLE_FROM}."
    )
    return out


def column_specs(f: dict, codes: dict[str, int]) -> list[dict]:
    """The columns, in STANDARD_COLUMNS order (minus detail_level)."""
    return [
        {
            "name": "year",
            "type": "int32",
            "nullable": False,
            "example": 2025,
            "description": (
                f"Calendar year of birth, {YEARS_TEXT}; no prenatal care figure "
                f"in {_span(NO_FIGURES)} (OASIS's -4 years)."
            ),
        },
        {
            "name": "county_fips",
            "type": "string",
            "example": FULTON,
            "description": (
                "5-digit FIPS of the mother's county of residence (FK to the "
                "counties dimension); NULL on Georgia's statewide row."
            ),
        },
        {
            "name": "tract_geoid",
            "type": "string",
            "description": "Always NULL: state and county rows only.",
        },
        bp.demographic_column(SETTING),
        bp.mother_age_column(SETTING, f["missing"]),
        payer_column(f),
        measure_column(),
        percent_column(f, codes),
        count_column(f),
        births_column(f),
    ]


# =============================================================================
# 7. Quality checks (§15b)
# =============================================================================


def blackout_check() -> dict:
    """Decision 1: no figure exactly in OASIS's -4 years."""
    terms = " OR ".join(
        f"({MEASURE} = '{m}' AND year IN ({', '.join(map(str, years))}))"
        for m, years in BLACKOUT.items()
    )
    return {
        "name": "no_figure_exactly_in_oasis_missing_records_years",
        "description": (
            f"{COUNT} and {KEY_METRIC} are NULL in OASIS's -4 years (every "
            f"measure {_span(NO_FIGURES)}; {LATE} and {KOTELCHUCK} also "
            f"{TRANSITION_YEAR}); in every other year {COUNT} is NULL only with "
            f"{KEY_METRIC} (our masks) or on race_unknown (its residual); "
            "count_null_only_where_masked pins how many."
        ),
        "dimension": "completeness",
        "query": (
            f"SELECT COUNT(*) FROM {{object}} WHERE (({terms}) AND ({COUNT} IS NOT "
            f"NULL OR {KEY_METRIC} IS NOT NULL)) OR (NOT ({terms}) AND {COUNT} IS "
            f"NULL AND {KEY_METRIC} IS NOT NULL)"
        ),
        "mustBe": 0,
    }


def blackout_sql() -> str:
    """SQL true on a row of OASIS's -4 years."""
    return " OR ".join(
        f"({MEASURE} = '{m}' AND year IN ({', '.join(map(str, years))}))"
        for m, years in BLACKOUT.items()
    )


def quality_checks(proof: bp.ProofTally, f: dict) -> list[dict]:
    """The helper's (known-status mode: the row's own proof; the 0-of-0
    bound; the masks' NULL checks, the count's pinned outside OASIS's -4
    years) plus OASIS's -4 years."""
    shared = bp.quality_checks(
        SETTING,
        proof.max_gap_births,
        missing=f["missing"],
        race=f["race_mask"],
        count_null_extra=blackout_sql(),
    )
    return [*shared, blackout_check()]


def measure_non_additive() -> dict:
    return {
        "column": MEASURE,
        "reason": (
            "The measures overlap: a birth with no prenatal care counts in all "
            "three, and late care or few visits usually make care inadequate on "
            f"the Kotelchuck index, so {COUNT} summed across measures counts the "
            f"same births two or three times; {BIRTHS} is every birth of the "
            "place and group, repeated on every measure row."
        ),
    }


def emit_contract(f: dict, codes: dict[str, int], proof: bp.ProofTally) -> None:
    """Emit the ODCS contract for the gold this run just wrote."""
    write_data_dictionary(
        output_dir=GOLD_DIR,
        name=TOPIC,
        description=description_text(),
        title=TITLE,
        summary=SUMMARY,
        columns=column_specs(f, codes),
        source=(
            f"{bh.SOURCE} (inadequate Kotelchuck index, late or no prenatal care "
            "and fewer than 5 prenatal care visits, with their percents; birth "
            "certificates)"
        ),
        source_url=bh.SOURCE_URL,
        update_frequency="annual",
        year_range=(EXPECTED_YEARS[0], EXPECTED_YEARS[-1]),
        limitations=limitations_text(f),
        usage=USAGE,
        quality_checks=quality_checks(proof, f),
        # OASIS withholds percents and, in its -4 years, counts: NULL means
        # withheld, not published or undefined; a 0 count is OASIS's own zero.
        suppressed_to_null=True,
        zero_is_real=True,
        non_additive=[measure_non_additive()],
        search_aliases={
            "en": [
                "pregnancy checkups",
                "prenatal visits",
                "pregnancy doctor visits",
                "kotelchuck index",
                "first trimester care",
                "maternal care",
                "medicaid prenatal care",
                "late prenatal care",
                "prenatal care insurance",
                "births with few visits",
            ],
            "es": [
                "cuidado prenatal",
                "chequeos del embarazo",
                "visitas prenatales",
                "visitas al médico embarazo",
                "índice de kotelchuck",
                "atención materna",
                "cuidado prenatal tardío",
                "cuidado prenatal medicaid",
                "primer trimestre control",
                "nacimientos sin cuidado prenatal",
            ],
        },
    )


# =============================================================================
# 8. Pipeline
# =============================================================================


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    manifest = TransformManifest(topic=TOPIC, bronze_dir=BRONZE_DIR, gold_dir=GOLD_DIR)

    years = bh.check_bronze_years(EXPECTED_YEARS)
    manifest.add_note("mother_age_list", bh.check_page_mother_ages())
    manifest.add_note("payer_list", bp.check_page_payers())
    manifest.add_note(
        "oasis_missing_records_years",
        {m: list(y) for m, y in BLACKOUT.items()},
    )
    gold, codes, proof = bp.build_gold(SETTING, years, manifest)
    # The §4b mask (no percent without births, decision 6) ran per year and is
    # on the manifest. OASIS's figures (pins, denominators, breaks) are
    # checked first, then our 20%-missing mask (Shane, 2026-10-29, decision
    # 4) NULLs the rows with over 20% of births of unknown care status.
    pre = facts(gold, manifest, proof, codes)
    # Our masks, after OASIS's figures are checked: 0 of 0 (its bound needs
    # every count), the race mask (decision 3), then the 20%-missing mask
    # (decision 4, with its bounded extension).
    gold, no_known = bp.mask_no_known_status(gold, SETTING, manifest)
    gold, race = bp.mask_unknown_race(gold, SETTING, manifest)
    gold, missing = bp.mask_missing_share(gold, SETTING, manifest)
    f = masked_facts(gold, manifest, codes, pre, missing, race, no_known)

    spike_result = check_null_rate_spikes(gold, METRIC_COLUMNS)
    if spike_result.status != "pass":
        logger.warning(f"NULL-rate spikes: {spike_result.details}")
    validate_output(
        gold,
        required_non_null=[
            "year",
            "demographic",
            bh.MOTHER_AGE_COL,
            bp.PAYER_COL,
            MEASURE,
        ],
    )

    manifest.record_gold_from_dataframe(gold)
    manifest.compute_metric_stats(gold, METRIC_COLUMNS)
    bh.export_by_year(gold, GOLD_DIR, SETTING.layout, years)
    manifest.write(GOLD_DIR)

    emit_contract(f, codes, proof)

    rows = gold.height
    del gold
    gc.collect()
    run_topic_validation(GOLD_DIR)
    logger.info(f"{TOPIC} transform complete: {rows:,} rows")


if __name__ == "__main__":
    main()

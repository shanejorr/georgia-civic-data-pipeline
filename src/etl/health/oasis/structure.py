"""Generate ``bronze-data-structure.md`` for an OASIS ``dtt_<module>`` bronze directory.

The ``/bronze-data-structure`` skill's recipes read CSV and Excel; OASIS bronze
is raw GetData JSON (gzipped) with its request body beside it. This module
applies the skill to that layout: it decodes every response with its request
(``_dtt.decode``, using the page script saved in ``config/``), and writes the
report in the skill's format — overview, provenance (from ``_provenance.md``),
the checksum table of every data file, the measure-family assessment (mapped
to the topic ids in ``docs/health-data-sources.md``), one "era" per breakdown
with its columns, sample rows, per-measure statistics, cell-code counts and
the distinct row-header values, then ETL notes and the gold classification.

Run it after a module's pull finishes (re-run after any new files land, since
the checksum table must cover every file):

    uv run python -m src.etl.health.oasis.structure mortality [birth ...]
"""

from __future__ import annotations

import argparse
import collections
import datetime as dt
import gzip
import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path

from src.etl.health import _download as dl
from src.etl.health.oasis import _dtt
from src.etl.health.oasis.download import MODULE_TITLES, module_dir

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/oasis/structure.py"
STEM_RE = re.compile(
    r"^(?P<module>[a-z]+)_(?P<year>\d{4})(?:_(?P<source>[a-z0-9]+)_c(?P<batch>\d{2}))?"
    r"(?:_g(?P<geo>\d{2}))?_(?P<breakdown>[a-z-]+)$"
)

# --- measure families (docs/health-data-sources.md A1-A4, B3, B6, B7, E1) ---------


@dataclass(frozen=True)
class Family:
    event: str
    pattern: str  # regex on the measure value
    key_metric: str
    topics: str
    note: str = ""


NOT_IN_GOLD: tuple[tuple[str, str], ...] = (
    (
        r"SMR|SDR|SDDR|Significance",
        "significance flag (95% test vs the state), not a ratio",
    ),
    (
        r"Percent .*(by Cause|Within State|within State|by Mothers Age|by Race)",
        "computable from the counts and the all-causes / state rows",
    ),
    (r"Percent Population", "computable from the population counts"),
)

# Modules whose "Age" list is the mother's age (a kept birth breakdown), not the
# person's age (cut everywhere; pulled once as the life-table input).
MOTHER_AGE_MODULES = frozenset({"birth", "fetaldeath", "pregnancy", "infantmortcohort"})

# Modules whose headline is a population rate, where the rate/count split
# applies (decided 2026-10-27).
POPULATION_RATE_MODULES = frozenset(
    {
        "mortality",
        "mortalitydrugoverdoses",
        "mortalityadrd",
        "discharge",
        "er",
        "erinpatientdrugoverdoses",
        "dischargeadrd",
        "eradrd",
    }
)

RATE_SPLIT = (
    "Rate/count split (decided 2026-10-27): the rate topic holds the platform race "
    "groups (from the race x ethnicity rows) and sex, key metric the age-adjusted "
    "rate, with the count and population beside it. No count is tagged as a "
    "component of the age-adjusted rate; `pooled_rates` declares the crude rate = "
    "count / population (decided 2026-10-27). SES rows stay in bronze, with "
    "no count topic: OASIS's SES rates divide by the whole state population. Payer "
    "rows, where the page has them, go in a `..._by_payer` topic, key metric each "
    "payer's share of the total (its count / the all-payer count), with both counts "
    "beside it: OASIS's payer rates are invalid the same way."
)

FAMILIES: dict[str, tuple[Family, ...]] = {
    "mortality": (
        Family(
            "death (underlying cause)",
            r"^(Deaths|Death Rate|Age-Adjusted Death Rate)$",
            "Age-Adjusted Death Rate",
            "`deaths_by_cause_nchs_rankable`, `deaths_by_cause_georgia_rankable`, "
            "`deaths_by_cause_detailed` (one per cause grouping)",
            RATE_SPLIT + " The `age-sex` and `age-race-eth` files were pulled as "
            "life-table inputs for county life expectancy (A4; the topic was dropped "
            "2026-10-29), not a published breakdown.",
        ),
        Family(
            "years of potential life lost before 75",
            r"YPLL",
            "YPLL Rate",
            "`premature_death_ypll_nchs_rankable`, "
            "`premature_death_ypll_georgia_rankable` (one per rankable cause list)",
            "YPLL counts years, not deaths: choosing between it and deaths as the key "
            "metric would be arbitrary, the sign of a second family (doc A1). Decided "
            "2026-10-27: one topic per rankable cause list; key metric the YPLL rate "
            "(`rate_per_population`), YPLL years beside it (`count`), never tagged "
            "as a component; `pooled_rates` declares the YPLL rate = YPLL / population "
            "under 75 (OASIS's population module, ages under 75 summed; it reproduces "
            "the 2024 rates exactly).",
        ),
    ),
    "population": (
        Family(
            "resident population (Census estimates)",
            r"^Population$",
            "Population",
            "none served: the `num_population` of the OASIS rate topics and the "
            "population under 75 of the county YPLL topics",
            "Serving it would repeat Census estimates.",
        ),
    ),
    "birth": (
        Family(
            "live birth",
            r"^(Births|Birth Rate|General Fertility Rate)$",
            "Birth Rate",
            "`births`, `births_by_payer`",
            "The general fertility rate exists only for all mothers' ages. Payer "
            "rows go in the `births_by_payer` topic, key metric each payer's share "
            "of births (decided 2026-10-27): OASIS's birth rate by payer uses the "
            "same denominator for every payer (checked 2024).",
        ),
        Family(
            "birth outcome (low/very low birthweight, preterm)",
            r"Low Birthweight|Premature",
            "Percent Low Birthweight <2,500 grams",
            "`birth_outcomes`",
            "Percents leave unknowns out of the denominator: births is not their "
            "`metric_component` denominator.",
        ),
        Family(
            "prenatal care adequacy",
            r"Prenatal|Kotelchuck",
            "Percent Births with Late or No Prenatal Care",
            "`prenatal_care`",
            "Missing for 2007-2014 (too many missing values).",
        ),
        Family(
            "tobacco use in pregnancy",
            r"Tobacco",
            "Percent Births to Mothers that Used Tobacco During Pregnancy",
            "`maternal_tobacco_use`",
        ),
        Family(
            "breastfeeding", r"Breastfed", "Percent Births Breastfed", "`breastfeeding`"
        ),
        Family(
            "other birth characteristics (low priority)",
            r"Unmarried|12th Grade|First Births|Repeat Births|Birth Interval|Alcohol",
            "—",
            "none planned (doc A2, low priority)",
            "Mother's education is cut as a breakdown; these stay in bronze.",
        ),
    ),
    "fetaldeath": (
        Family(
            "fetal death (20+ weeks)",
            r"Fetal",
            "Fetal Mortality Rate",
            "`fetal_deaths`",
        ),
    ),
    "pregnancy": (
        Family(
            "pregnancy (births + fetal deaths + induced terminations)",
            r"^(Pregnancies|Pregnancy Rate)$",
            "Pregnancy Rate",
            "`pregnancies`",
            "Totals include induced terminations (likely only those reported in "
            "Georgia); a derived termination count needs a deliberate decision.",
        ),
        Family(
            "first and repeat pregnancies (low priority)",
            r"First|Repeat",
            "—",
            "none planned (doc A2)",
        ),
    ),
    "infantmortality": (
        Family(
            "infant death, by year of death",
            r"(Infant|Neonatal|Postneonatal) (Deaths|Mortality Rate)$",
            "Infant Mortality Rate",
            "`infant_deaths`",
            "Model the age at death (early neonatal, late neonatal, postneonatal) as "
            "a column with infant as its total; the 19 causes nest. Checked on "
            "2024: every row has infant = neonatal + postneonatal and neonatal = "
            "early + late neonatal; `All Causes` (817 Georgia infant deaths) is the "
            "total, and the other 18 causes overlap (they sum to 987, e.g. "
            "`Prematurity` within `Fetal and Infant Conditions`), so `cause` needs "
            "`non_additive`.",
        ),
    ),
    "infantmortcohort": (
        Family(
            "infant death, by year of birth (linked cohort)",
            r"PPOR - .*(Deaths|Mortality Rate)$",
            "PPOR - Infant Mortality Rate",
            "`infant_deaths_birth_cohort` (optional, low)",
            "Never mix with the period file: they count different sets of deaths "
            "(Georgia 2024: 805 deaths to babies born in 2024, rate 6.37 per 1,000 "
            "births, vs 817 deaths in 2024 in `dtt_infantmortality`). The page "
            "ends in 2024. Ages nest exactly (infant = neonatal + postneonatal; "
            "neonatal = early + late) and counties and mother's age sum to the "
            "state. Gestational age falls 15-39 short of the total in 2008-2014 "
            "and 2021, and birthweight 15 short in 2021 (deaths with the value "
            "not stated, which the lists do not show), so their `all` row is the "
            "published total, never a sum.",
        ),
    ),
    "discharge": (
        Family(
            "hospital discharge (principal diagnosis)",
            r"^(Hospital Discharges|Hospital Discharge Rate|"
            r"Age-Adjusted Hospital Discharge Rate)$",
            "Age-Adjusted Hospital Discharge Rate",
            "`hospital_discharges_by_cause`",
            "OASIS hides the age-adjusted rate of `All Causes` as `-3` (numerator "
            "over denominator in some age group) for Georgia and 83-142 counties "
            "every year; the cause rows have it. The deduplicated age-adjusted "
            "rate is published there (Georgia 2024: 7,221.9 per 100,000). "
            "Decided 2026-10-27: the age-adjusted rate stays the key metric, NULL "
            "on those `All Causes` rows with a `null_meaning` saying OASIS "
            "withholds it, with the crude rate and count beside it; the "
            "deduplicated family stays in bronze. The cause list is nested "
            "(chapters, then causes) and covers only part of the stays: the 13 "
            "chapters sum to "
            "755,499 of 1,105,975 in 2024 (no pregnancy chapter), and `Selected "
            "Causes Total` (524,151) matches neither, so cause is `non_additive` "
            "and the total is `All Causes`. Counties, sexes, payers and race "
            "groups sum to the state; SES groups miss 281 stays with no SES "
            "group. " + RATE_SPLIT,
        ),
        Family(
            "deduplicated discharges (people, not stays)",
            r"^Deduplicated|"
            r"Age-Adjusted Deduplicated",
            "—",
            "bronze only for now (doc B3)",
        ),
    ),
    "er": (
        Family(
            "emergency room visit",
            r"^(Emergency Room Visits|Emergency Room Visit Rate|"
            r"Age-Adjusted Emergency Room Visit Rate)$",
            "Age-Adjusted Emergency Room Visit Rate",
            "`er_visits_by_cause`",
            "The page starts in 2002. Georgia's age-adjusted rate is published "
            "(2024: 36,150.7 per 100,000; 4,030,949 visits), but OASIS hides it "
            "as `-3` (numerator over denominator in some age group) for 2-85 "
            "counties a year on `All Causes` (and on `Respiratory Diseases` in "
            "2002 and 2009); the deduplicated rate is published there. As for "
            "discharges (decided 2026-10-27), the age-adjusted rate stays the key "
            "metric, NULL on those rows, with the crude rate and count beside it. "
            "The cause "
            "list is nested (chapters, then causes) and covers part of the "
            "visits: the 13 chapters sum to 2,605,701 in 2024, and `Selected "
            "Causes Total` (1,506,849) matches neither, so cause is "
            "`non_additive` and the total is `All Causes`. Counties, sexes, "
            "payers and race groups sum to the state; SES groups miss 985 "
            "visits with no SES group. " + RATE_SPLIT,
        ),
        Family(
            "deduplicated ER visits (people, not visits)",
            r"Deduplicated",
            "—",
            "bronze only for now (doc B3)",
        ),
    ),
    "acsc": (
        Family(
            "preventable hospital discharge",
            r"^(Hospital Discharges|Percent Ambulatory Care Sensitive Conditions)$",
            "Percent Ambulatory Care Sensitive Conditions",
            "`preventable_hospitalizations`",
            "The condition column is `non_additive`: three nested groups. "
            "Avoidable, acute and chronic each equal the sum of their listed "
            "conditions and add up to `Total Ambulatory Care Sensitive "
            "Conditions`, which `Selected Causes Total` repeats (exact on every "
            "state and county row, 2000-2025, for discharges and ER visits). "
            "The percent is ACSC discharges over all discharges in the place "
            "(Georgia 2024: 205,497 discharges, 18.58%). Counties, payers and "
            "sexes sum to the state.",
        ),
        Family(
            "preventable ER visit",
            r"^(Emergency Room Visits|"
            r"Percent ER Ambulatory Care Sensitive Conditions)$",
            "Percent ER Ambulatory Care Sensitive Conditions",
            "`preventable_er_visits`",
            "ER data start in 2002: 2000 and 2001 return 0 visits and 0% on every "
            "row, which means not collected, so those years are NULL (or left "
            "out) in gold, never zero. Georgia 2024: 680,529 visits, 16.88%.",
        ),
    ),
    "std": (
        Family(
            "sexually transmitted infection case",
            r"Sexually Transmitted",
            "Age-Adjusted Sexually Transmitted Infection Rate",
            "`sexually_transmitted_infections` and `congenital_syphilis`",
            "Congenital syphilis rates are per 100,000 live births (Georgia 2023: "
            "127 cases, 101.6) and it has no age-adjusted rate (`-2`): keep it in "
            "its own topic. The other causes are disjoint: they sum to `Selected "
            "Causes Total`, which leaves out congenital syphilis, and that falls "
            "0-17 short of `All STD Except Congenital Syphilis` in 2000-2014 "
            "(exact from 2015; Georgia 2023: 109,777), so the cause total is the "
            "published `All` row, never a sum. The page ends in 2023. Counts under "
            "5 are hidden (`-7`), mostly syphilis stages in counties.",
        ),
    ),
    "mortalitydrugoverdoses": (
        Family(
            "drug overdose death (all intents)",
            r"^(Deaths|Death Rate|Age-Adjusted Death Rate)$",
            "Age-Adjusted Death Rate",
            "`drug_overdose_deaths`",
            "Drug type is `non_additive` (fentanyl is inside all opioids). The "
            'page offers six causes, all "Without F-Codes" (deaths coded to '
            "drug-use disorders, ICD-10 F codes, are left out, as in the CDC "
            "overdose definition); `Drug Overdoses Without F-Codes` is the total. "
            "Georgia: 1,390 deaths in 2019, 2,521 in 2023, 1,679 in 2025. "
            + RATE_SPLIT,
        ),
    ),
    "erinpatientdrugoverdoses": (
        Family(
            "nonfatal overdose ER visit or hospitalization",
            r".",
            "Age-Adjusted ER-Inpatient Visit Rate",
            "`drug_overdose_hospital_visits`",
            "Model the setting as a column (`er`, `inpatient`) with combined as its "
            "total: ER + inpatient = combined (exact on all 531,300 rows with three "
            "values). The page starts in 2016. Four drug causes nest (fentanyl and "
            "heroin inside any opioid, inside any drug), so cause is "
            "`non_additive`; the `Selected Causes Total` row equals `any drug "
            "overdose` (Georgia 2024: 16,547 ER + 9,191 inpatient = 25,738), not a "
            "sum. " + RATE_SPLIT,
        ),
    ),
    "mortalityadrd": (
        Family(
            "dementia (ADRD) death",
            r"^(Deaths|Death Rate|Age-Adjusted Death Rate)$",
            "Age-Adjusted Death Rate",
            "`dementia_deaths` (later)",
            "Causes nest: the 13 top-level causes sum exactly to `All ADRD "
            "Causes` on every state and county row, 2000-2025 (Georgia 2024: "
            "10,815 deaths, age-adjusted 89.4). Alzheimer's subtypes sum to "
            "`Alzheimer's Disease` except on 60 place-years (1-24 short, Georgia "
            "2009-2014), and the `Other Degenerative Diseases` subtypes fall 2-88 "
            "short of their parent every year, so parents are published rows, "
            "never sums. `Selected Causes Total` (7,796 in 2024) is not the total. "
            "Nine causes are 0 in every year (probably codes U.S. death coding does "
            "not use, not verified); keep them only if a gold topic wants the "
            "full list. Counties and sexes sum to the state; SES groups miss 1 "
            "death in 2024. " + RATE_SPLIT,
        ),
    ),
    "dischargeadrd": (
        Family(
            "dementia (ADRD) hospital discharge",
            r".",
            "Age-Adjusted Hospital Discharge Rate",
            "`dementia_hospital_discharges` (later)",
            "The page starts in 2016 (Georgia 2024: 4,057 discharges, "
            "age-adjusted 30.5). Causes do not add up cleanly: the 13 top-level "
            "causes differ from `All ADRD Causes` on 103 place-years (2024: 4,065 vs "
            "4,057), and the `Other Degenerative Diseases` subtypes exceed their "
            "parent (2024: 370 vs 262); only the Alzheimer's subtypes sum "
            "exactly. Cause is `non_additive`; parents and the total are "
            "published rows, never sums, and `Selected Causes Total` (1,473) is "
            "not the total. Counties, sexes and payers sum to the state; SES "
            "groups miss 2 in 2024. " + RATE_SPLIT,
        ),
    ),
    "eradrd": (
        Family(
            "dementia (ADRD) ER visit",
            r".",
            "Age-Adjusted Emergency Room Visit Rate",
            "`dementia_er_visits` (later)",
            "The page starts in 2016 (Georgia 2024: 4,141 visits, age-adjusted "
            "31.7). 2025 drops to 3,070, mostly `Unspecified Dementia` (2,750 to "
            "1,541), while all-cause ER visits rose (`dtt_er`). Decided "
            "2026-10-27 (Shane): hold 2025 back; the topic publishes 2016-2024, and "
            "2025 stays in bronze until a later OASIS release or DPH explains the "
            "drop. Causes do not add up cleanly: the 13 top-level "
            "causes differ from `All ADRD Causes` on 320 place-years (2024: "
            "4,238 vs 4,141), and the `Other Degenerative Diseases` subtypes "
            "exceed their parent (2024: 206 vs 161); only the Alzheimer's "
            "subtypes sum exactly. Cause is `non_additive`; parents and the "
            "total are published rows, never sums, and `Selected Causes Total` "
            "(895) is not the total. Counties, sexes, payers and SES groups sum "
            "to the state. " + RATE_SPLIT,
        ),
    ),
}


def classify_measure(module: str, measure: str) -> tuple[str, str]:
    """('family', topics) or ('not_in_gold', reason) for one measure."""
    for pattern, reason in NOT_IN_GOLD:
        if re.search(pattern, measure):
            return "not_in_gold", reason
    for fam in FAMILIES.get(module, ()):
        if re.search(fam.pattern, measure):
            return "family", fam.event
    return "not_in_gold", "no family assigned (review)"


# --- collecting statistics ----------------------------------------------------------


@dataclass
class MeasureStats:
    cells: int = 0
    zeros: int = 0  # null in the raw JSON = zero
    codes: collections.Counter = field(default_factory=collections.Counter)
    minimum: float | None = None
    maximum: float | None = None

    def add(self, cell: _dtt.Cell, raw_null: bool) -> None:
        self.cells += 1
        if raw_null:
            self.zeros += 1
        if cell.code is not None:
            self.codes[cell.code] += 1
        elif isinstance(cell.value, (int, float)):
            v = float(cell.value)
            self.minimum = v if self.minimum is None else min(self.minimum, v)
            self.maximum = v if self.maximum is None else max(self.maximum, v)


@dataclass
class BreakdownStats:
    files: int = 0
    years: set = field(default_factory=set)
    sources: set = field(default_factory=set)
    rows: int = 0
    summary_rows: int = 0
    dims: list = field(default_factory=list)
    labels: dict = field(
        default_factory=lambda: collections.defaultdict(collections.Counter)
    )
    measures: dict = field(default_factory=dict)
    sample: list = field(default_factory=list)
    sample_file: str = ""
    copies: set = field(default_factory=set)


def collect(module: str) -> tuple[dict[str, BreakdownStats], list[str], list[str]]:
    out = module_dir(module)
    js = (out / "config" / "js" / f"wq.page.{module}.js").read_text(
        encoding="utf-8-sig"
    )
    rules = _dtt.parse_page_script(js).row_dims
    stats: dict[str, BreakdownStats] = {}
    unreadable: list[str] = []
    measures_seen: list[str] = []
    for resp_path in sorted(out.glob("*/*.json.gz")):
        stem = resp_path.name.removesuffix(".json.gz")
        m = STEM_RE.match(stem)
        req_path = resp_path.with_name(stem + ".request.json")
        if not m or not req_path.exists():
            unreadable.append(
                f"{resp_path.parent.name}/{resp_path.name} (no request/name)"
            )
            continue
        try:
            request = json.loads(req_path.read_bytes())
            response = json.loads(gzip.decompress(resp_path.read_bytes()))
            rows = _dtt.decode(request, response, rules)
        except (ValueError, OSError) as exc:
            unreadable.append(f"{resp_path.parent.name}/{resp_path.name} ({exc})")
            continue
        bd = stats.setdefault(m["breakdown"], BreakdownStats())
        bd.files += 1
        bd.years.add(m["year"])
        if request.get("CauseSource"):
            bd.sources.add(request["CauseSource"])
        block = len(response["rowHeaders"]) * len(request["Measure"])
        bd.copies.add(len(response["values"]) // block if block else 0)
        for measure in request["Measure"]:
            if measure not in measures_seen:
                measures_seen.append(measure)
        dims = _dtt.row_dims(rules, request)
        if not bd.dims:
            bd.dims = dims
        raw = response["values"]
        per_row = len(request["Measure"])
        for r, row in enumerate(rows):
            bd.rows += 1
            if row.is_summary:
                bd.summary_rows += 1
            for dim, label in row.headers.items():
                if dim == "Geography" and row.is_summary:
                    continue
                if dim == "Cause" and request.get("CauseSource"):
                    dim = f"Cause ({request['CauseSource']})"
                bd.labels[dim][label] += 1
            for k, measure in enumerate(request["Measure"]):
                ms = bd.measures.setdefault(measure, MeasureStats())
                ms.add(row.cells[measure], raw[r * per_row + k] is None)
        if m["year"] == max(bd.years) and not bd.sample:
            picks = [row for row in rows if not row.is_summary][:5]
            bd.sample = picks
            bd.sample_file = f"{resp_path.parent.name}/{resp_path.name}"
    return stats, measures_seen, unreadable


# --- rendering ---------------------------------------------------------------


def _fmt(v) -> str:
    if v is None:
        return "—"
    if isinstance(v, float):
        if v.is_integer():
            return f"{int(v):,}"
        return f"{v:,.2f}" if abs(v) >= 100 else f"{v:.4g}"
    return f"{v:,}" if isinstance(v, int) else str(v)


def _provenance_lines(out: Path) -> list[str]:
    text = (
        (out / "_provenance.md").read_text()
        if (out / "_provenance.md").exists()
        else ""
    )
    rows = [ln for ln in text.splitlines() if ln.startswith("| */*.json.gz")]
    if not rows:
        return ["- See `_provenance.md` (not found)."]
    cells = [c.strip() for c in rows[0].strip("|").split("|")]
    return [
        f"- **Source URL**: {cells[2]} (copied from `_provenance.md`)",
        f"- **Retrieved**: {cells[3]} (UTC)",
        f"- **Method**: {cells[4]}; each response saved gzipped as returned, with the "
        "exact request body beside it",
    ]


def render(module: str) -> str:
    out = module_dir(module)
    stats, measures, unreadable = collect(module)
    today = dt.datetime.now(dt.UTC).date().isoformat()
    years = sorted(set().union(*(s.years for s in stats.values()))) if stats else []
    n_files = len(dl.data_files(out))
    lines: list[str] = [
        f"# dtt_{module} — Bronze Data Structure",
        "",
        f"Generated by `{SCRIPT}` on {today} (re-run it after new files land).",
        "",
        "## Overview",
        "",
        f"- Topic: dtt_{module} (shared OASIS bronze; tracked `retired: true`)",
        f"- Source: Georgia DPH OASIS Data Table Tool, {MODULE_TITLES[module]}",
        f"- Files: {n_files} data files: "
        f"{sum(s.files for s in stats.values())} responses "
        f"(`*.json.gz`) with their request bodies (`*.request.json`), spanning "
        f"{years[0] if years else '?'}-{years[-1] if years else '?'}, plus the page "
        "config under `config/`",
        f"- Unreadable files: {', '.join(unreadable) if unreadable else 'none'}",
        "- Year representation: the request's `Times` (one year per request); the same "
        "year is the folder name and the second part of the file name",
        "- Filename-to-data year offset: same",
        "- Detail levels: state (`Georgia` row) and county (159 counties; `Unknown "
        "Georgia County` where the module lists it); `County Summary` and "
        "`Selected … Total` rows are OASIS totals over the selection, not levels",
        "- Percentage scale: percents are 0-100; rates are per 100,000 (births, "
        "fertility and pregnancy rates per 1,000; infant and fetal rates per 1,000 "
        "births)",
        f"- Checksums generated: {today}",
        "",
        "## Source Provenance",
        "",
        *_provenance_lines(out),
        "",
        "## File Checksums",
        "",
        f"Generated: {today}",
        "",
        "| File | SHA-256 |",
        "|------|---------|",
        dl.checksum_rows(out),
        "",
        "## Summary",
        "",
        f"OASIS {MODULE_TITLES[module]} for Georgia and its counties, one request per "
        "breakdown and year. Measures pulled (every measure the page offers): "
        + "; ".join(f"`{m}`" for m in measures)
        + ".",
        "",
    ]
    lines += _render_families(module, measures)
    lines += [
        "## Eras",
        "",
        "Every response has the same layout (row headers per dimension, then one "
        "value per measure); the 'eras' below are the request shapes, one per "
        "breakdown. Row dimensions and measures are identical across years "
        "within a breakdown unless noted.",
        "",
    ]
    for i, (bd_name, bd) in enumerate(sorted(stats.items()), start=1):
        lines += _render_breakdown(i, bd_name, bd)
    lines += _render_etl(module, stats)
    lines += _render_gold(module, measures, stats)
    return "\n".join(lines) + "\n"


def _render_families(module: str, measures: list[str]) -> list[str]:
    fams = FAMILIES.get(module, ())
    lines = [
        "## Measure-Family Assessment",
        "",
        f"- **Families found**: {len(fams)}",
        "- **Verdict**: "
        + (
            "SINGLE TOPIC"
            if len(fams) == 1
            else f"SPLIT REQUIRED into {len(fams)} families"
        )
        + " (this directory is shared bronze: each proposed topic runs its own "
        "pipeline against it, and the sibling reports cross-reference each other)",
        "",
        "| Family | Event measured | Metric columns | Proposed key metric "
        "| Proposed topic |",
        "|--------|----------------|----------------|--------------------|----------------|",
    ]
    for i, fam in enumerate(fams, start=1):
        cols = [
            m for m in measures if classify_measure(module, m) == ("family", fam.event)
        ]
        lines.append(
            f"| {i} | {fam.event} | {', '.join(f'`{c}`' for c in cols) or '—'} | "
            f"`{fam.key_metric}` | {fam.topics} |"
        )
    lines.append("")
    for fam in fams:
        if fam.note:
            lines.append(f"- **{fam.event}**: {fam.note}")
    excluded = [
        (m, classify_measure(module, m)[1])
        for m in measures
        if classify_measure(module, m)[0] == "not_in_gold"
    ]
    if excluded:
        lines.append(
            "- **Not in gold**: " + "; ".join(f"`{m}` ({r})" for m, r in excluded)
        )
    lines.append(
        "- Within a family, counts and rates measure the same event. A count is a "
        "`metric_component` only of a key metric that is a plain ratio of published "
        "counts (a percent, a payer share); crude rates take `pooled_rates` with a "
        "population beside them; an age-adjusted key metric has no component "
        "(decided 2026-10-27)."
    )
    return lines + [""]


def _render_breakdown(i: int, name: str, bd: BreakdownStats) -> list[str]:
    lines = [
        f"### Era {i}: breakdown `{name}`",
        "",
        f"- Files: {bd.files} responses; years {min(bd.years)}-{max(bd.years)} "
        f"({len(bd.years)} years)"
        + (f"; cause groupings: {', '.join(sorted(bd.sources))}" if bd.sources else ""),
        f"- Rows: {bd.rows:,} decoded, of which {bd.summary_rows:,} are OASIS summary "
        "rows (`County Summary` / `Selected … Total`)",
        f"- Row dimensions: {', '.join(bd.dims)}",
    ]
    if bd.copies - {1}:
        lines.append(
            f"- The response repeats its value list ({sorted(bd.copies)} copies); "
            "the first copy is read (the others agree)"
        )
    lines += ["", "| Column | Description |", "|--------|-------------|"]
    for dim in bd.dims:
        n = sum(len(v) for k, v in bd.labels.items() if k.split(" (")[0] == dim)
        lines.append(f"| {dim} | row header: {n} distinct values |")
    for measure in bd.measures:
        lines.append(
            f"| {measure} | measure value (numeric; `null` = 0; negative = code) |"
        )
    lines += [
        "",
        "#### Sample Data",
        "",
        f"From `{bd.sample_file}` (first non-summary rows):",
        "",
    ]
    shown = list(bd.measures)[:4]
    lines.append("| " + " | ".join(bd.dims + shown) + " |")
    lines.append("|" + "---|" * (len(bd.dims) + len(shown)))
    for row in bd.sample:
        cells = [row.headers.get(d, "") for d in bd.dims]
        for measure in shown:
            c = row.cells.get(measure)
            cells.append(
                "—"
                if c is None
                else (f"code {c.code}" if c.code is not None else _fmt(c.value))
            )
        lines.append("| " + " | ".join(cells) + " |")
    lines += [
        "",
        "#### Statistics",
        "",
        "| Measure | Cells | Zeros (`null`) | Coded (no value) | Min | Max |",
        "|---------|------:|---------------:|-----------------:|----:|----:|",
    ]
    for measure, ms in bd.measures.items():
        lines.append(
            f"| {measure} | {ms.cells:,} | {ms.zeros:,} | {sum(ms.codes.values()):,} | "
            f"{_fmt(ms.minimum)} | {_fmt(ms.maximum)} |"
        )
    lines += [
        "",
        "#### Null Counts",
        "",
        "There are no missing cells: `null` in a response means zero (counted "
        "above). Cells with no value carry a negative code (next table).",
        "",
        "#### Categorical Columns",
        "",
        "| Column | Distinct Values (rows) |",
        "|--------|----------------|",
    ]
    label_dims = [d for d in bd.dims if d != "Cause"] + sorted(
        d for d in bd.labels if d.startswith("Cause")
    )
    for dim in label_dims:
        vals = bd.labels[dim]
        if dim == "Geography" and len(vals) > 12:
            text = f"{len(vals)} values: Georgia, the counties" + (
                ", Unknown Georgia County" if "Unknown Georgia County" in vals else ""
            )
        else:
            text = ", ".join(f"{k} ({v:,})" for k, v in vals.most_common())
        lines.append(f"| {dim} | {text} |")
    lines += [
        "",
        "#### Suppression Markers",
        "",
        "| Measure | Codes (count) |",
        "|---------|---------------|",
    ]
    for measure, ms in bd.measures.items():
        if ms.codes:
            text = ", ".join(
                f"`{c}` {n:,} ({_dtt.NEG_CODES.get(c) or _dtt.FLAG_CODES.get(c)})"
                for c, n in sorted(ms.codes.items())
            )
            lines.append(f"| {measure} | {text} |")
    return lines + [""]


def _render_etl(module: str, stats: dict[str, BreakdownStats]) -> list[str]:
    lines = [
        "## ETL Considerations",
        "",
        "- **Read with the request.** Decode each response with its `.request.json` "
        "via `src.etl.health.oasis._dtt.decode` (row dimensions from the saved page "
        "script in `config/js/`): `values` is row-major, one value per measure in "
        "request order.",
        "- **`null` is zero**, never missing. Negative values are reasons for no value "
        "(`-5` rate on 1-4 events suppressed; `-1`/`-2` no or zero population; `-3` "
        "numerator over denominator; `-4`, `-6`, `-7`, `-8`): NULL in gold with a "
        "matching `null_meaning`. Never recompute a hidden rate from the counts.",
        "- **Drop summary rows** (`County Summary`, `Selected … Total`); drop the "
        "`All …` rows of a breakdown except as the `all` total.",
        "- **Breakdowns are one-way** (race x ethnicity crossed), never crossed with "
        "each other: a gold row is one breakdown's value with every other list at "
        "`all`. The race x ethnicity rows give the platform race groups (`hispanic` of "
        "any race; non-Hispanic white, black, asian, native_american, "
        "pacific_islander, multiracial) plus `race_unknown` = total minus the known "
        "groups.",
        "- **SES and payer rates are invalid where checked** (deaths, discharges, "
        "ER visits, dementia discharges, births): every group's rate uses the same "
        "denominator as the total. Age-adjusted rates exist only for all ages; "
        "on age rows OASIS repeats the all-ages value, so never read it there.",
        "- **Geography:** county names map to FIPS through the counties dimension "
        "(the page's `geographies.json` in `config/data/` carries FIPS); `Georgia` is "
        "the state row.",
        "- **Year:** calendar year from the request (`Times`), 2000 on.",
    ]
    if module in ("discharge", "er"):
        lines.append(
            "- Breakdowns were pulled for the OASIS Detailed grouping only "
            "(no-breakdown rows cover all three groupings), decided 2026-10-24."
        )
    if module in ("birth", "acsc"):
        lines.append("- This module returns its value list twice; read the first copy.")
    return lines + [""]


def _render_gold(module: str, measures: list[str], stats) -> list[str]:
    dims = sorted({d for s in stats.values() for d in s.dims})
    lines = [
        "## Gold Schema Classification",
        "",
        "| Bronze Column | Gold Role | Gold Name | Notes |",
        "|---------------|-----------|-----------|-------|",
        "| Geography (county name) | fact_key | county_fips | via the counties "
        "dimension; "
        "`Georgia` -> state row (NULL FKs) |",
        "| request `Times` | fact_key | year | calendar year |",
    ]
    demo = {"Race", "Ethnicity", "Sex", "SES Vulnerability"}
    for dim in dims:
        if dim == "Geography":
            continue
        if dim == "SES Vulnerability" and module in POPULATION_RATE_MODULES:
            lines.append(
                "| SES Vulnerability | not_in_gold | — | bronze only, no count "
                "topic (decided 2026-10-27) |"
            )
        elif dim == "SES Vulnerability":
            lines.append(
                "| SES Vulnerability | fact_key | demographic | open: only if this "
                "module's SES figures prove valid (they divide by births or visits, "
                "unverified); needs an SES category in the demographics dimension |"
            )
        elif dim == "Payor" and (
            module in POPULATION_RATE_MODULES or module == "birth"
        ):
            lines.append(
                "| Payor | fact_categorical | payer | the `..._by_payer` topic only, "
                "with no `all` row (Shane, 2026-10-29: its share was always 1; All "
                "Payors' count is `<count>_all_payers` on every payer row, the "
                "share's denominator) and no rows for a payer in years it was not "
                "recorded; key metric the payer's share of the total (decided "
                "2026-10-27). The ACSC and births percent topics keep All Payors as "
                "payer `all` |"
            )
        elif dim in demo:
            lines.append(
                f"| {dim} | fact_key | demographic | one-way breakdown into the "
                "demographics dimension (race from race x ethnicity) |"
            )
        elif dim == "Age" and module in MOTHER_AGE_MODULES:
            lines.append(
                "| Age (mother's age) | fact_categorical | mother_age | own "
                "categorical with an `all` total; a birth breakdown, kept |"
            )
        elif dim == "Age":
            lines.append(
                "| Age | not_in_gold | — | life-table input only (A4, dropped) |"
            )
        elif dim == "Cause":
            lines.append(
                "| Cause | fact_categorical | cause | per cause grouping "
                "(one topic per grouping); computed `all_other_causes` for the "
                "rankable lists |"
            )
        else:
            lines.append(
                f"| {dim} | fact_categorical | {re.sub(r'[^a-z]+', '_', dim.lower())} "
                "| own categorical with an `all` total |"
            )
    for measure in measures:
        kind, why = classify_measure(module, measure)
        if kind == "family":
            lines.append(
                f"| {measure} | fact_metric | (topic-specific) | family: {why} |"
            )
        else:
            lines.append(f"| {measure} | not_in_gold | — | {why} |")
    return lines + [""]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("modules", nargs="+")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for module in args.modules:
        text = render(module)
        dest = module_dir(module) / "bronze-data-structure.md"
        dest.write_text(text)
        logger.info("wrote %s (%d lines)", dest, text.count("\n"))


if __name__ == "__main__":
    main()

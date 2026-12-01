"""Shared logic for the OASIS drug overdose modules (deaths, ER/inpatient visits).

OASIS's two overdose Data Table Tool pages (``mortalitydrugoverdoses``,
``erinpatientdrugoverdoses``) share one cause list shape that the rate-topic
helper (``_rate_topic.py``) does not cover:

- the request's ``CauseSource`` is ``Drug Overdoses``; the page's option file
  keys the list's total under a label different from its value (deaths:
  ``All Drug Overdoses`` -> ``Drug Overdoses Without F-Codes``), then one
  opioid group whose first entry is the group itself and the rest the opioid
  types listed under it, so ``_rate_topic.check_page_cause_tree`` cannot read
  it (:func:`check_page_drug_tree` does);
- the categories are **drug types that overlap**: a death or visit counts in
  every drug type it involves (OASIS: "not mutually exclusive"), and the
  types nest (fentanyl's synthetic opioids inside the natural, semi-synthetic
  and synthetic opioids, inside all opioids, inside every overdose). So no
  residual and no partition check: the gold column is declared
  ``non_additive`` and :func:`subset_checks` gives the contract checks (each
  type never exceeds its parent);
- OASIS's ``Selected Causes Total`` row is the list's own total, not a sum of
  the selected categories (deaths, every response 2000-2025, counts and
  rates), which the rate helper's summary check does not test for a list
  that is neither exclusive nor nested: :func:`check_selected_total_is_total`
  does, reading each response once more (small files);
- the gold column is ``drug_type``, not ``cause``: the underlying cause is
  always a drug poisoning, and the categories are the drugs listed among the
  other causes (ICD-10 T40 codes). The rate helper builds ``cause``;
  :func:`rename_cause` renames it (and its manifest entry) after the helper's
  pins, and :func:`export_by_year` writes the renamed layout.

A topic supplies a :class:`DrugTree` (the page's tree pinned, OASIS label ->
gold code, the subset parents) and uses the rate helper for everything else.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import polars as pl

from src.etl.health.oasis import _hospital as hosp
from src.etl.health.oasis import _rate_topic as rt
from src.utils.transformers import (
    HEALTH_DETAIL_LEVEL_FILES,
    TransformManifest,
    export_to_parquet,
)

CAUSE_SOURCE = "Drug Overdoses"
SLUG = "drugoverdose"  # _dtt.cause_source_slug("Drug Overdoses")
DRUG_COL = "drug_type"

# The hospital module's fentanyl type (ER/inpatient visits) is ICD-10-CM
# T40.41 only, a code that began 2020-10-01: OASIS shows 0 fentanyl visits in
# every place, group and setting through 2020 (October-December 2020
# included). Shane's rule (2026-10-29, decision 1): its rows of the years
# before FENTANYL_RECORDED_FROM are dropped (they were NULL before).
FENTANYL = "fentanyl"
FENTANYL_CODE_START = "2020-10-01"
FENTANYL_RECORDED_FROM = 2021
FENTANYL_REASON = (
    "code_began_2020_10_01 (decision 1, Shane 2026-10-29): OASIS identifies "
    "fentanyl only by ICD-10-CM T40.41, a code that began 2020-10-01, and shows "
    "0 fentanyl visits in every place, group and setting through 2020; its rows "
    "of those years are dropped, not served (no value can exist)"
)


def fentanyl_drop_rules(
    years: Sequence[int], column: str = "cause"
) -> tuple[hosp.DropRule, ...]:
    """The fentanyl rows of ``years`` before :data:`FENTANYL_RECORDED_FROM`
    (``column``: the rate helper's ``cause`` while building, ``drug_type``
    for gold checks)."""
    early = tuple(y for y in years if y < FENTANYL_RECORDED_FROM)
    if not early:
        return ()
    return (hosp.DropRule(column, FENTANYL, early, FENTANYL_REASON),)


@dataclass(frozen=True)
class DrugTree:
    """An overdose page's drug list, pinned.

    ``page`` is the option file's tree as served: ``{page key: [values]}`` in
    the page's order (the total's key is not its value). ``codes`` maps every
    OASIS value to its gold code, the total (``total_label``, the request's
    ``CauseParentFirstItem``) to ``"all"``. ``parents`` maps every other
    code to the code it is a subset of (by the module's ICD-10 definitions;
    the data must agree, :func:`subset_checks`).
    """

    page: dict[str, list[str]]
    total_label: str
    codes: dict[str, str]
    parents: dict[str, str]

    def __post_init__(self) -> None:
        if self.codes.get(self.total_label) != "all":
            raise ValueError(f"{self.total_label!r} must map to 'all'")
        served = [v for values in self.page.values() for v in values]
        if sorted(served) != sorted(self.codes):
            raise ValueError("every page value needs a code, and only those")
        if len(set(self.codes.values())) != len(self.codes):
            raise ValueError("two labels share a gold code")
        others = {c for c in self.codes.values() if c != "all"}
        if set(self.parents) != others:
            raise ValueError("every drug type but 'all' needs a parent")
        if not set(self.parents.values()) <= others | {"all"}:
            raise ValueError("a parent is not a drug type")

    @property
    def valid_values(self) -> list[str]:
        """The gold enum: ``all`` first, then the page's order."""
        return list(self.codes.values())

    def cause_list(self) -> rt.CauseList:
        """The rate helper's view: overlapping categories, no residual, no
        groups (so its summary check tests only that a several-cause response
        carries a Selected Causes Total row; :func:`check_selected_total_is_total`
        tests what the row holds)."""
        return rt.CauseList(
            source=CAUSE_SOURCE,
            slug=SLUG,
            total_label=self.total_label,
            codes=self.codes,
            exclusive=False,
            residual=None,
        )


def check_page_drug_tree(topic: rt.RateTopic, tree: DrugTree) -> dict[str, list[str]]:
    """Stop unless the page's drug list is ``tree.page`` exactly (keys,
    values, order). Returns the served tree, for the manifest."""
    script = rt.page_script(topic.bronze_dir, topic.module)
    path = topic.bronze_dir / "config" / script.catalog["causes"]
    page = json.loads(path.read_text(encoding="utf-8-sig"))
    if list(page) != [CAUSE_SOURCE]:
        raise ValueError(f"{path.name}: cause sources {list(page)}")
    served = {
        g: [item["value"] for item in items] for g, items in page[CAUSE_SOURCE].items()
    }
    if served != tree.page or list(served) != list(tree.page):
        raise ValueError(
            f"{path.name}: the page's drug list differs from the pinned tree; "
            f"update the tree, the codes and the prose. Page: {served}"
        )
    return served


def _same(a: pl.Expr, b: pl.Expr) -> pl.Expr:
    """NULL-aware equality within OASIS's float precision."""
    both = a.is_not_null() & b.is_not_null()
    close = (a - b).abs() <= 1e-9 * pl.max_horizontal(pl.lit(1.0), a.abs())
    return (a.is_null() & b.is_null()) | (both & close)


def check_selected_total_is_total(
    topic: rt.RateTopic, years: Sequence[int], total_label: str
) -> dict[str, int]:
    """Stop unless OASIS's ``Selected Causes Total`` row equals the list's
    total row (count and both rates, NULL-aware) on every row (places,
    County Summary, every group and its Selected ... Total) of every response
    of the topic's breakdowns.

    Reads each response once more (the rate helper drops the summary rows as
    it reads). Returns rows compared per breakdown, for the manifest.
    """
    rules = rt.page_rules(topic.bronze_dir, topic.module)
    cols = list(topic.measures.columns.values())
    compared: dict[str, int] = {}
    for year in years:
        for breakdown in rt.BREAKDOWNS:
            for path in rt.response_files(
                topic.bronze_dir, topic.module, year, breakdown, SLUG
            ):
                frame, _ = rt.decode_file(
                    path, rules, topic.measures.columns, year=year, fill_dims=["Cause"]
                )
                keys = [
                    c
                    for c in frame.columns
                    if c in (rt.GEO, "Race", "Ethnicity", "Sex")
                ]
                selected = frame.filter(pl.col("Cause") == rt.SELECTED_CAUSES)
                total = frame.filter(pl.col("Cause") == total_label)
                if selected.height != total.height or not selected.height:
                    raise ValueError(
                        f"{path.name}: {selected.height} {rt.SELECTED_CAUSES} rows, "
                        f"{total.height} {total_label!r} rows"
                    )
                joined = selected.select(keys + cols).join(
                    total.select(keys + cols), on=keys, how="full", suffix="_t"
                )
                bad = joined.filter(
                    ~pl.all_horizontal(
                        [_same(pl.col(c), pl.col(f"{c}_t")) for c in cols]
                    )
                )
                if bad.height:
                    raise ValueError(
                        f"{path.name}: {rt.SELECTED_CAUSES} differs from "
                        f"{total_label!r} on {bad.height} rows: {bad.head(5)}"
                    )
                compared[breakdown] = compared.get(breakdown, 0) + joined.height
    return compared


def rename_cause(frame: pl.DataFrame, manifest: TransformManifest) -> pl.DataFrame:
    """``cause`` (the rate helper's column) -> :data:`DRUG_COL`, in the frame
    and in the manifest's categorical record."""
    manifest.categorical_mappings[DRUG_COL] = manifest.categorical_mappings.pop("cause")
    return frame.rename({"cause": DRUG_COL})


def gold_layout(
    topic: rt.RateTopic,
) -> tuple[list[str], dict[str, pl.DataType], list[str]]:
    """The rate helper's layout with ``cause`` renamed: standard columns,
    target types, natural keys."""

    def _swap(cols):
        return [DRUG_COL if c == "cause" else c for c in cols]

    types = {
        (DRUG_COL if k == "cause" else k): v for k, v in topic.target_types.items()
    }
    return _swap(topic.standard_columns), types, _swap(topic.natural_keys)


def export_by_year(
    gold: pl.DataFrame,
    gold_dir: Path,
    standard_columns: list[str],
    years: Sequence[int],
) -> None:
    """``export_to_parquet`` one year at a time (as ``_rate_topic.export_by_year``,
    which writes the helper's own ``cause`` layout)."""
    for year in years:
        export_to_parquet(
            gold.filter(pl.col("year") == year),
            gold_dir,
            standard_columns,
            detail_level_files=HEALTH_DETAIL_LEVEL_FILES,
        )


def subset_checks(
    tree: DrugTree,
    count_col: str,
    event: str,
    *,
    extra_grain: Sequence[str] = (),
    absent: Mapping[str, str] | None = None,
    note: str = "",
) -> list[dict]:
    """Contract quality checks: in every place, year, demographic (and
    ``extra_grain``, such as the hospital module's ``setting``), each drug
    type's count never exceeds its parent's (one check per parent), and every
    drug type is present. ``absent`` maps a drug type to the SQL condition
    under which its row may be missing (fentanyl before its code existed);
    ``note`` ends each description. ``event`` is the plural noun ("deaths")."""
    absent = dict(absent or {})
    by_parent: dict[str, list[str]] = {}
    for child, parent in tree.parents.items():
        by_parent.setdefault(parent, []).append(child)
    keys = ", ".join(["year", "county_fips", "demographic", *extra_grain])
    scope = ", ".join(["place", "year", "demographic", *extra_grain])
    scope = " and ".join(scope.rsplit(", ", 1))
    checks = []
    for parent, children in by_parent.items():
        cases = ", ".join(
            f"MAX(CASE WHEN {DRUG_COL} = '{c}' THEN {count_col} END) AS {c}"
            for c in children
        )
        exceeds = " OR ".join(
            (
                f"({c} IS NULL AND NOT ({absent[c]})) OR {c} > p"
                if c in absent
                else f"{c} IS NULL OR {c} > p"
            )
            for c in children
        )
        checks.append(
            {
                "name": f"drug_types_never_exceed_{parent}",
                "description": (
                    f"In every {scope}, the {event} of "
                    f"{', '.join(children)} never exceed {parent}'s: each is a "
                    "subset of it (the types overlap, so they need not add up "
                    f"to it).{f' {note}' if note else ''}"
                ),
                "dimension": "consistency",
                "query": (
                    f"SELECT COUNT(*) FROM (SELECT {keys}, "
                    f"MAX(CASE WHEN {DRUG_COL} = '{parent}' THEN {count_col} END) "
                    f"AS p, {cases} FROM {{object}} GROUP BY {keys}) "
                    f"WHERE p IS NULL OR {exceeds}"
                ),
                "mustBe": 0,
            }
        )
    return checks


def overlap_counts(
    gold: pl.DataFrame, parts: Mapping[str, Sequence[str]], count_col: str
) -> dict[str, dict[int, int]]:
    """Georgia (``all``) per year: for each named parent, its listed parts'
    deaths minus its own (a positive value means at least that many deaths
    counted in two of the parts)."""
    state = gold.filter(
        pl.col("county_fips").is_null() & (pl.col("demographic") == "all")
    )
    out: dict[str, dict[int, int]] = {}
    for parent, kids in parts.items():
        wide = state.pivot(on=DRUG_COL, index="year", values=count_col).sort("year")
        diff = wide.select(
            "year", (pl.sum_horizontal(list(kids)) - pl.col(parent)).alias("d")
        )
        out[parent] = dict(diff.iter_rows())
    return out

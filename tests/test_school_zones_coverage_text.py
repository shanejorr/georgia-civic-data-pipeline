"""The coverage text served to the public reads as plain, finished sentences.

A gap or ``not_available`` lookup returns the district's coverage ``reason``
verbatim, and ``/coverage`` serves ``reason`` and ``best_lead``. That text is
assembled by ``transform.build_coverage`` from the registry's ``blocker``,
``best_lead``, ``gap_reason``, ``level_notes``, ``extension_note`` and
``levels_not_offered`` text plus generated sentences (coverage shortfalls,
gaps, annexations). These tests check it for every district without gold:

- every registry field that is served is a full sentence free of internal
  research vocabulary (dataset acronyms, workflow tiers, reviewer names,
  vendor tenant ids, request details);
- the assembled ``reason`` / ``best_lead`` of every district, under synthetic
  measurements that exercise every generated sentence, is too;
- the registry seeder's sentence splitter keeps whole sentences;
- every reason the per-school status table can serve for a school without a
  zone (a rule's sentence, or a judgment entry's ``reason`` in
  ``exclusions.yaml``) is too, and an entry's ``evidence`` is never what is
  served.
"""

from __future__ import annotations

import re

import numpy as np
import polars as pl
import pytest

from src.etl.education.school_zones.school_attendance_zones import (
    _inventory as inventory,
)
from src.etl.education.school_zones.school_attendance_zones import (
    _registry as reg,
)
from src.etl.education.school_zones.school_attendance_zones import (
    seed_registry,
    transform,
)

# Internal words a member of the public should never be served.
INTERNAL = [
    r"\bTIGER\b",
    r"\bSABS\b",
    r"Block Assignment File",
    r"\btiers?\b",
    r"prior pass",
    r"\b(?:Claude|Codex|Kimi|Fable)\b",
    r"\bRecommendation\b",
    r"\btenant\b",
    r"\bHTTP\b",
    r"RedistrictId",
    r"GetClientData",
    r"\bLEAID\b",
    r"\bkm2\b",
    r"Wayback",
    r"schools dimension",
]
INTERNAL_RE = re.compile("|".join(INTERNAL), re.IGNORECASE)


def problems(text: str | None) -> list[str]:
    """What is wrong with one served text (empty when it reads as finished)."""
    if not text:
        return []
    out = []
    if m := INTERNAL_RE.search(text):
        out.append(f"internal term {m.group()!r}")
    stripped = text.rstrip()
    if not stripped.endswith((".", "?", "!")):
        out.append("does not end with a full stop")
    if stripped.endswith((";.", ",.", "..")) or "; " in stripped[-3:]:
        out.append("ends mid-sentence")
    if stripped.count("(") != stripped.count(")"):
        out.append("unbalanced parenthesis")
    if m := re.search(r"\b(?:Elementary|Middle|High): [a-z]", stripped):
        out.append(f"lower-case sentence start after {m.group()!r}")
    return out


def served_registry_text(d: reg.District) -> list[tuple[str, str]]:
    fields = [
        ("blocker", d.blocker),
        ("pending", d.pending),
        ("best_lead", d.best_lead),
        ("gap_reason", d.gap_reason),
        ("extension_note", d.extension_note),
    ]
    fields += [(f"level_notes.{lv}", t) for lv, t in d.level_notes.items()]
    fields += [
        (f"levels_not_offered.{lo.level}", lo.reason) for lo in d.levels_not_offered
    ]
    return [(k, str(v)) for k, v in fields if v]


@pytest.fixture(scope="module")
def districts() -> dict[str, reg.District]:
    return reg.load_sources()


def test_registry_text_served_to_the_public_is_plain_and_finished(districts):
    bad = [
        (code, key, p, text[:80])
        for code, d in sorted(districts.items())
        for key, text in served_registry_text(d)
        for p in problems(text)
    ]
    assert not bad, f"{len(bad)} served registry texts need rewording: {bad}"


def _zones_frame(districts: dict[str, reg.District]) -> pl.DataFrame:
    """One synthetic zone row per district, level and source method."""
    rows = []
    for code, d in districts.items():
        if not d.zoned:
            continue
        for z in d.zones:
            method = (
                "district_outline"
                if z.adapter == "district_outline"
                else "official_gis"
            )
            for level in z.levels:
                rows.append(
                    {
                        "district_code": code,
                        "zone_level": level,
                        "method": method,
                        "accuracy_class": "authoritative_vector",
                        "currency_status": "current_presumed",
                    }
                )
    return pl.DataFrame(rows)


SCENARIOS = {
    # A short level: one grade with no zone, then a land shortfall elsewhere.
    "short": lambda level: (
        0.9,
        0.95,
        ["06"] if level == "middle" else [],
        {"edge": 12, "interior": 1234, "outside": 0},
    ),
    # A complete level with small populated gaps and an annexation since 2020.
    "complete": lambda level: (
        0.999,
        0.999,
        [],
        {"edge": 48, "interior": 23, "outside": 901},
    ),
    # Only slivers along the district line.
    "edge_only": lambda level: (
        0.999,
        1.0,
        [],
        {"edge": 5, "interior": 0, "outside": 0},
    ),
}


@pytest.mark.parametrize("scenario", sorted(SCENARIOS))
def test_assembled_coverage_text_is_plain_and_finished(
    districts, scenario, monkeypatch
):
    df = _zones_frame(districts)
    measure = SCENARIOS[scenario]
    monkeypatch.setattr(
        transform,
        "level_coverage",
        lambda df, geoms, code, level: measure(level),
    )
    some = next(c for c, d in sorted(districts.items()) if d.zoned and d.tier != "N")
    withheld = [
        {
            "district_code": some,
            "zone_level": "elementary",
            "source_school_name": "NEW SCHOOL",
        }
    ]
    cov = transform.build_coverage(
        districts, df, np.empty(df.height, dtype=object), withheld
    )
    assert cov.height == len(districts)
    bad = [
        (code, col, p, (text or "")[-80:])
        for code, reason, lead in cov.select(
            "district_code", "reason", "best_lead"
        ).iter_rows()
        for col, text in (("reason", reason), ("best_lead", lead))
        for p in problems(text)
    ]
    assert not bad, f"{len(bad)} coverage texts need rewording: {bad}"


def test_generated_sentences_read_plainly():
    assert transform._grade_words(["06"]) == "grade 6"
    assert transform._grade_words(["k", "01"]) == "kindergarten and grade 1"
    assert transform._grade_words(["06", "07", "08"]) == "grades 6, 7 and 8"
    notes = transform._gap_notes("elementary", {"edge": 15, "interior": 1939})
    assert notes == [
        "Elementary: 1,939 residents (2020 census) live in areas inside the district "
        "that no zone covers. 15 more live in slivers along the district line, where "
        "the source's outer edge stops short of the Census Bureau's district outline."
    ]
    assert not problems(transform._outside_note(634))


@pytest.mark.parametrize(
    ("text", "first"),
    [
        (
            "No current public geometry. Best recoverable material is the 2010 maps "
            "plus 2010 written descriptions; a 2015-16 survey is newer. More.",
            "No current public geometry.",
        ),
        ("Mr. Smith's maps (U.S. Census). Next.", "Mr. Smith's maps (U.S. Census)."),
        ("A list; no stop", "A list; no stop."),
    ],
)
def test_first_sentences_end_at_a_sentence_end(text, first):
    assert seed_registry._first_sentences(text) == first


def test_first_sentences_never_cuts_at_a_semicolon():
    text = (
        "Best material is the 2010 maps plus 2010 written descriptions; a 2015-16 "
        "survey is newer. The current zones are not public."
    )
    two = seed_registry._first_sentences(text, n=2)
    assert two == text
    assert seed_registry._first_sentences(text, n=1).endswith("is newer.")


# ── exclusion reasons: the status table's no_zone rows ─────────────────────

# Research shorthand an exclusion reason must not carry (it belongs in the
# entry's unpublished ``evidence``).
EXCLUSION_INTERNAL_RE = re.compile(
    r"snapshot|Infofinder|n_basis|rule-based|confirm with|NCES files|"
    r"\b(?:WTOC|WRDW|WRBL|WTVM)\b|\b20\d\d-\d\d-\d\d\b",
    re.IGNORECASE,
)

# Every rule ``InventorySchool.rules`` can give.
INVENTORY_RULES = {
    "charter",
    "virtual",
    "no_grades",
    "pre_k_only",
    *inventory.NCES_TYPE_RULES.values(),
}


def exclusion_problems(text: str) -> list[str]:
    out = problems(text)
    if not reg.is_sentence(text):
        out.append("not a finished sentence")
    if m := EXCLUSION_INTERNAL_RE.search(text):
        out.append(f"research shorthand {m.group()!r}")
    return out


@pytest.fixture(scope="module")
def exclusions() -> dict[str, dict[str, dict]]:
    return reg.load_exclusions()


def _served(exclusions) -> list[tuple[str, dict]]:
    """Entries that exclude a school (``zoned: true`` entries serve nothing)."""
    return [
        (f"{d}/{s}", spec)
        for d, schools in sorted(exclusions.items())
        for s, spec in sorted(schools.items())
        if not spec.get("zoned")
    ]


def test_every_rule_has_a_category_and_a_sentence():
    assert set(reg.RULE_CATEGORY) == INVENTORY_RULES
    assert set(reg.RULE_REASON) == INVENTORY_RULES
    assert set(reg.RULE_CATEGORY.values()) <= set(reg.NO_ZONE_CATEGORIES)
    assert len(set(reg.NO_ZONE_CATEGORIES)) == len(reg.NO_ZONE_CATEGORIES)


def test_exclusion_reasons_served_to_the_public_are_plain_and_finished(exclusions):
    texts = [(f"rule {rule}", text) for rule, text in sorted(reg.RULE_REASON.items())]
    texts += [(key, reg.no_zone_reason(spec)) for key, spec in _served(exclusions)]
    bad = [(key, p, text[:80]) for key, text in texts for p in exclusion_problems(text)]
    assert not bad, f"{len(bad)} exclusion reasons need rewording: {bad}"


def test_exclusion_categories_are_in_the_enum(exclusions):
    bad = [
        key
        for key, spec in _served(exclusions)
        if reg.no_zone_category(spec) not in reg.NO_ZONE_CATEGORIES
    ]
    assert not bad


def test_exclusion_evidence_and_rule_labels_are_never_served(exclusions):
    """What is served is the rule's sentence or the judgment ``reason``: never
    ``evidence``, and never the seeder's "rule-based: ..." label."""
    for key, spec in _served(exclusions):
        served = reg.no_zone_reason(spec)
        evidence = str(spec.get("evidence") or "")
        assert not evidence or (evidence not in served and served != evidence), key
        if spec.get("rule"):
            assert served in reg.RULE_REASON.values(), key
            assert served != spec["reason"], key

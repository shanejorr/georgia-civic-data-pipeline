"""Seed ``sources.yaml`` and ``exclusions.yaml`` from the research and the dims.

Adds what is missing and never rewrites a reviewed entry:

- a ``sources.yaml`` entry for every standard district not yet present — Tier N
  districts get their full ``district_outline`` entry (zones, the expected
  one-school-per-grade inventory, terms); Tier D/E districts get their blocker
  and best lead from ``school-zones/school-zone-findings.jsonl``; Tier A/B/C
  districts get a ``pending`` stub that their collection phase replaces;
- a rule-based ``exclusions.yaml`` entry (``rule: charter`` etc.) for every
  active school a rule excludes, and a report of rule entries the dimension no
  longer supports.

Judgment exclusions (with their ``category`` and public ``reason``) and alias
maps are hand-edited in the YAML files; the seeder writes rule entries only and
carries every other key through unchanged.

Usage (from the repo root)::

    uv run python -m \\
        src.etl.education.school_zones.school_attendance_zones.seed_registry
"""

from __future__ import annotations

import json
import logging
import re
from collections import defaultdict
from pathlib import Path

from src.etl.education.school_zones.school_attendance_zones import _registry as reg
from src.etl.education.school_zones.school_attendance_zones._inventory import (
    is_excluded,
    load_inventory,
    standard_districts,
)
from src.etl.education.school_zones.school_attendance_zones._levels import (
    LEVELS,
    ZONED_GRADES,
    grades_between,
)

logger = logging.getLogger(__name__)

FINDINGS = Path("school-zones/school-zone-findings.jsonl")

SOURCES_HEADER = """\
# School attendance-zone source registry — one entry per standard district.
# Read by download.py (what to fetch) and transform.py (how to build zones).
# Seeded by seed_registry.py (adds missing districts only; never rewrites an
# entry). Everything else is reviewed by hand. URLs are copied verbatim.
# Field guide: docs/school-attendance-zones.md.
"""
EXCLUSIONS_HEADER = """\
# Active schools that get no attendance zone, per district.
# `rule:` entries are derived from the schools dimension and NCES directory by
# seed_registry.py (charter, NCES school type, virtual, pre-K only) and are
# re-checked by the transform; their published category and reason come from
# the rule (_registry.RULE_CATEGORY, RULE_REASON). Entries without `rule:` are
# reviewed judgment calls (alternative programs NCES files as regular schools,
# choice/magnet schools, schools closed since the dimension's snapshot). One
# may also stand in for a rule entry whose NCES flag is wrong for the school
# (drop `rule:`; say so in `evidence:`; the seeder then leaves it alone). Each
# carries a `category:` (_registry.NO_ZONE_CATEGORIES) and a `reason:` that is
# published as written in the per-school status table: one plain sentence for
# the public. Research notes go in `evidence:`, which is never published.
"""

N_TERMS = {
    "redistribution": "allowed",
    "summary": (
        "District outline from U.S. Census Bureau TIGER/Line (public domain); "
        "one-school-per-grade status from the NCES CCD directory (public domain)."
    ),
    "url": "https://www.census.gov/data/developers/about/terms-of-service.html",
}


def _findings() -> dict[str, dict]:
    return {
        (r := json.loads(line))["district_code"]: r
        for line in FINDINGS.read_text().splitlines()
        if line.strip()
    }


# Words that end with a full stop inside a sentence: a cut after one of these
# (or after a single capital, an initial such as "Jack P.") is not a sentence end.
_ABBREVIATIONS = frozenset(
    {
        "st", "dr", "rd", "ave", "mt", "ft", "no", "vs", "inc", "co", "jr", "sr",
        "mr", "mrs", "ms", "dist", "approx", "ga", "e.g", "i.e", "u.s", "etc",
    }
)  # fmt: skip


def _sentence_ends(text: str) -> list[int]:
    """Indexes just past each full stop, ``?`` or ``!`` that ends a sentence:
    followed by a space and a capital (or an opening parenthesis), and not
    after an abbreviation or an initial. A semicolon never ends a sentence."""
    ends = []
    for m in re.finditer(r"[.!?](?=\s+[A-Z(])", text):
        if m.group() == ".":
            word = re.search(r"([A-Za-z.]+)\.$", text[: m.end()])
            token = word.group(1) if word else ""
            if token.lower() in _ABBREVIATIONS or re.fullmatch(r"[A-Z]", token):
                continue
        ends.append(m.end())
    return ends


def _first_sentences(text: str | None, n: int = 1, limit: int = 400) -> str | None:
    """The first ``n`` whole sentences of ``text`` (whitespace-collapsed).

    The result always ends at a sentence end; text longer than ``limit`` is cut
    back to its last whole sentence within the limit (or kept whole when even
    the first sentence is longer), never mid-sentence."""
    if not text:
        return None
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"^Second look \([0-9-]+\):\s*", "", text)
    ends = _sentence_ends(text) + [len(text)]
    cut = ends[min(n, len(ends)) - 1]
    fitting = [e for e in ends[: min(n, len(ends))] if e <= limit]
    if cut > limit and fitting:
        cut = fitting[-1]
    out = text[:cut].strip()
    if out and out[-1] not in ".!?":
        out = out.rstrip(";,: ") + "."
    return out


def _de_entry(name: str, tier: str, f: dict) -> dict:
    """A Tier D/E entry: why there are no zones, and the best lead."""
    sl = f.get("second_look") or {}
    blocker = _first_sentences(
        sl.get("best_source_summary") or sl.get("tier_reason") or f.get("notes"), n=2
    )
    questions = sl.get("open_questions") or []
    lead = _first_sentences(questions[0], n=2) if questions else None
    if not lead and f.get("records_request_ask"):
        lead = "Records request for " + _first_sentences(f["records_request_ask"], n=1)
    return {"name": name, "tier": tier, "blocker": blocker, "best_lead": lead}


def _n_entry(code: str, name: str, excluded: dict[str, dict]) -> dict:
    """A Tier N entry: one zoned school per grade, zone = district outline."""
    candidates = [
        s for s in load_inventory()[code] if not is_excluded(s, {code: excluded})
    ]
    per_grade: dict[str, list[str]] = defaultdict(list)
    expected: dict[str, list[str]] = defaultdict(list)
    for s in candidates:
        for level, lo, hi in s.bands:
            if s.school_code not in expected[level]:
                expected[level].append(s.school_code)
            for g in grades_between(lo, hi):
                per_grade[g].append(s.school_code)
    shared = {g: v for g, v in per_grade.items() if len(v) > 1}
    if shared:
        raise reg.RegistryError(
            f"Tier N district {code} {name}: grades served by more than one "
            f"zoned candidate {shared} — add the extra schools to "
            "exclusions.yaml with a reason, or reclassify the district"
        )
    missing = [g for g in ZONED_GRADES if g not in per_grade]
    levels = [lv for lv in LEVELS if expected.get(lv)]
    entry: dict = {
        "name": name,
        "tier": "N",
        "terms": dict(N_TERMS),
        "zones": [{"id": "outline", "adapter": "district_outline", "levels": levels}],
        "expected_schools": {lv: expected[lv] for lv in levels},
    }
    if missing:
        entry["notes"] = (
            f"No zoned school serves grade(s) {', '.join(missing)}; record the "
            "receiving district under levels_not_offered."
        )
    return entry


def seed() -> None:
    districts = standard_districts()
    findings = _findings()
    missing_findings = set(districts) - set(findings)
    if missing_findings:
        raise reg.RegistryError(
            f"districts missing from findings: {sorted(missing_findings)}"
        )

    # ── exclusions: add rule entries, report stale ones ──
    exclusions_raw = reg._load_yaml(reg.EXCLUSIONS_FILE)
    exclusions: dict[str, dict] = {
        str(d): dict(v or {}) for d, v in exclusions_raw.items()
    }
    added_rules = 0
    live_rule_keys: set[tuple[str, str]] = set()
    for code, schools in load_inventory().items():
        for s in schools:
            rules = s.rules()
            if not rules:
                continue
            live_rule_keys.add((code, s.school_code))
            bucket = exclusions.setdefault(code, {})
            if s.school_code not in bucket:
                bucket[s.school_code] = {
                    "name": s.name,
                    "rule": ", ".join(rules),
                    "reason": f"rule-based: {', '.join(rules)}",
                }
                added_rules += 1
    stale = [
        (d, s)
        for d, schools in exclusions.items()
        for s, spec in schools.items()
        if spec.get("rule") and (d, s) not in live_rule_keys
    ]
    for d, s in stale:
        logger.warning(f"exclusions.yaml[{d}][{s}] rule no longer applies — review")
    exclusions = {
        d: dict(sorted(v.items())) for d, v in sorted(exclusions.items()) if v
    }
    reg.EXCLUSIONS_FILE.write_text(EXCLUSIONS_HEADER + reg.dump_yaml(exclusions))
    logger.info(
        f"exclusions.yaml: {added_rules} rule entries added, {len(stale)} stale"
    )

    # ── sources: add missing districts ──
    sources_raw = reg._load_yaml(reg.SOURCES_FILE)
    entries: dict[str, dict] = {
        str(k): v for k, v in (sources_raw.get("districts") or {}).items()
    }
    added = 0
    for code, name in sorted(districts.items()):
        if code in entries:
            continue
        f = findings[code]
        tier = f["tier"]
        if tier == "N":
            entries[code] = _n_entry(code, name, exclusions.get(code, {}))
        elif tier in ("D", "E"):
            entries[code] = _de_entry(name, tier, f)
        else:
            entries[code] = {
                "name": name,
                "tier": tier,
                "pending": "Zones for this district have not been collected yet.",
            }
        added += 1
    out = {"version": 1, "districts": dict(sorted(entries.items()))}
    reg.SOURCES_FILE.write_text(SOURCES_HEADER + reg.dump_yaml(out))
    logger.info(f"sources.yaml: {added} districts added ({len(entries)} total)")


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    seed()


if __name__ == "__main__":
    main()

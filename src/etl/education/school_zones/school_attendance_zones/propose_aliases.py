"""Propose ``aliases.yaml`` entries for a district's source school names.

Runs each zone source's adapter ``extract`` on bronze, and for every source
name without an alias proposes the matching school from the district's active
inventory. By default nothing is written: the output is a YAML snippet to
review. After reviewing, ``--write-exact`` adds only the exact core-name
matches to ``aliases.yaml``; fuzzy and unmatched names are always resolved by
hand. The reviewed alias table is what the transform trusts.

Matching normalizes both names (case, punctuation, ``&``, and the generic
words ES/MS/HS/Elementary/Middle/High/School/...), then prefers an exact core
match among schools serving that level, then a unique fuzzy match (flagged).

Usage (from the repo root)::

    uv run python -m \\
        src.etl.education.school_zones.school_attendance_zones.propose_aliases 667
"""

from __future__ import annotations

import argparse
import difflib
import re

from src.etl.education.school_zones.school_attendance_zones import _registry as reg
from src.etl.education.school_zones.school_attendance_zones._inventory import (
    is_excluded,
    load_inventory,
)
from src.etl.education.school_zones.school_attendance_zones.adapters import (
    get_adapter,
)
from src.etl.education.school_zones.school_attendance_zones.download import BRONZE_DIR

ALIASES_HEADER = """\
# Source school name -> school_code, per district (reviewed). The transform
# trusts only this table: an unmatched source name blocks the build. Exact
# core-name matches may be added with propose_aliases.py --write-exact after
# review; fuzzy matches and renamed/stale vendor names are entered by hand.
"""

GENERIC = {
    "es", "ms", "hs", "elem", "elementary", "middle", "high", "school", "sch",
    "primary", "intermediate", "the", "of", "center", "k8", "k", "8", "ps",
    "is", "jr", "sr", "senior", "junior", "academy", "magnet", "zone",
}  # fmt: skip


def core(name: str) -> str:
    text = name.lower().replace("&", " and ").replace("’", "'")
    text = re.sub(r"[^a-z0-9 ]+", " ", text.replace("'", ""))
    tokens = text.split()
    # The schools dimension truncates names at 35 characters ("... Elementary
    # Sc"): a trailing fragment of a generic word is dropped too.
    if (
        tokens
        and len(tokens[-1]) >= 2
        and any(g.startswith(tokens[-1]) for g in GENERIC if len(g) > len(tokens[-1]))
    ):
        tokens = tokens[:-1]
    return " ".join(t for t in tokens if t not in GENERIC)


def propose(code: str, write_exact: bool = False) -> None:
    districts = reg.load_sources()
    aliases = reg.load_aliases().get(code, {})
    district = districts[code]
    exclusions = reg.load_exclusions()
    schools = [s for s in load_inventory()[code] if not is_excluded(s, exclusions)]
    found: dict[str, set[str]] = {}
    for source in district.zones:
        for raw in get_adapter(source.adapter).extract(
            district, source, BRONZE_DIR / code, None
        ):
            if raw.school_code is None:
                found.setdefault(raw.source_school_name, set()).add(raw.zone_level)
    lines, unmatched = [], []
    exact_found: dict[str, str] = {}
    # A name used at several levels (Henry: "Dutchtown" in the elementary,
    # middle and high layers) gets one level-qualified key per level.
    keys = [
        (
            f"{name}@{lv}" if len(levels) > 1 else name,
            name,
            {lv} if len(levels) > 1 else levels,
        )
        for name, levels in sorted(found.items())
        for lv in (sorted(levels) if len(levels) > 1 else [None])
    ]
    for key, src_name, levels in keys:
        if (
            key in aliases
            or src_name in aliases
            or src_name in district.held_new_schools
        ):
            continue
        cands = [
            s for s in schools if any(lv in levels for lv, _, _ in s.bands)
        ] or schools
        exact = [s for s in cands if core(s.name) == core(src_name)]
        if len(exact) == 1:
            s = exact[0]
            lines.append(f'  "{key}": "{s.school_code}"  # {s.name}')
            exact_found[key] = s.school_code
            continue
        scored = sorted(
            (
                (difflib.SequenceMatcher(None, core(src_name), core(s.name)).ratio(), s)
                for s in cands
            ),
            key=lambda t: -t[0],
        )
        if (
            scored
            and scored[0][0] >= 0.8
            and (len(scored) == 1 or scored[1][0] < scored[0][0] - 0.1)
        ):
            s = scored[0][1]
            score = scored[0][0]
            lines.append(f'  "{key}": "{s.school_code}"  # FUZZY {score:.2f}: {s.name}')
        else:
            best = ", ".join(
                f"{s.school_code} {s.name} ({r:.2f})" for r, s in scored[:3]
            )
            unmatched.append(
                f"  # UNMATCHED {key!r} ({', '.join(sorted(levels))}): best {best}"
            )
    print(f'"{code}":')
    print("\n".join(lines))
    if unmatched:
        print("\n".join(unmatched))
    zoned_codes = {c for codes in aliases.values() for c in codes}
    proposed = {ln.split('"')[3] for ln in lines}
    missing = [
        s for s in schools if s.bands and s.school_code not in zoned_codes | proposed
    ]
    if missing:
        print("  # active zoned-candidate schools with no source name:")
        for s in missing:
            print(f"  #   {s.school_code} {s.name} ({s.grade_low}-{s.grade_high})")
    if write_exact and exact_found:
        write_aliases(code, exact_found)
        print(f"  # wrote {len(exact_found)} exact matches to aliases.yaml")


def write_aliases(code: str, new: dict[str, str]) -> None:
    """Merge reviewed aliases for one district into aliases.yaml."""
    data = {
        d: {k: (v[0] if len(v) == 1 else list(v)) for k, v in m.items()}
        for d, m in reg.load_aliases().items()
    }
    merged = {**data.get(code, {}), **new}
    data[code] = dict(sorted(merged.items()))
    body = reg.dump_yaml({d: data[d] for d in sorted(data)})
    reg.ALIASES_FILE.write_text(ALIASES_HEADER + body)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("district", nargs="+")
    ap.add_argument("--write-exact", action="store_true")
    args = ap.parse_args()
    for code in args.district:
        propose(code, write_exact=args.write_exact)


if __name__ == "__main__":
    main()

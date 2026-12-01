"""Download NCI/CDC State Cancer Profiles county tables for the health domain.

Topics (``data/bronze/health/cancer/{topic}/``; ``docs/health-data-sources.md`` B2):

- ``cancer_incidence``: the incidence-rate table for every Georgia county
  (plus the state and US rows), one CSV per site x race x sex x stage, latest
  5-year window (2019-2023 at the first pull), as the site's
  ``incidencerates/index.php?...&output=1`` export serves it.
- ``cancer_mortality``: the death-rate table, one CSV per site x race x sex,
  latest 5-year window (2020-2024 at the first pull), from
  ``deathrates/index.php?...&output=1``.

The combinations are the ones the site's own form allows (checked against
``/j/incidenceratesDefines.js``, ``/j/incidencerates.js``,
``/j/deathratesDefines.js`` and ``/j/deathrates.js`` on 2026-10-23), so the
pull never asks for a combination the form cannot produce:

- sites: the form's ``cancer`` list; mortality has no ``400`` (female breast
  in situ);
- sex: both/male/female, except the sex-specific sites, which offer one sex
  only (female: 055, 400, 057, 058, 061; male: 066). The server silently
  substitutes the valid sex for an invalid one (``cancer=066&sex=2`` returns
  the male table), so asking for it would save a mislabeled duplicate;
- age: all ages (``001``), except childhood, whose only age is the site's own
  (516 -> ``016`` under 15; 515 -> ``015`` under 20);
- stage (incidence only): all stages (``999``) for every site, plus late stage
  (``211``) for the 18 sites in the form's ``selected_for_stage_late_data``.

Each CSV is saved byte for byte (UTF-8 text, though the server declares
ISO-8859-1: title lines, a header, the state, US and 159 county rows, then
footnotes). A combination with too few
cases still returns a full table with every value suppressed (``*``); those
are kept as served and listed in the provenance notes. A body that is not a
report (an HTML error page) fails the run and is not written.

File names: ``incd_c{site}_r{race}_s{sex}_a{age}_st{stage}.csv`` and
``death_c{site}_r{race}_s{sex}_a{age}.csv``, codes as in the URL (legend in
``_provenance.md``). The site serves only the latest window, so a new release
overwrites nothing unless ``--force`` is passed: move the old files aside (or
into a dated sub-folder) first to keep history.

Usage:
    uv run python -m src.etl.health.cancer.download [--topics a,b] [--force]
"""

from __future__ import annotations

import argparse
import collections
import logging
import re
from pathlib import Path

from src.etl.health import _download as dl

logger = logging.getLogger(__name__)

SCRIPT = "src/etl/health/cancer/download.py"
SUB_DIR = dl.BRONZE_ROOT / "cancer"
TOPICS = ("cancer_incidence", "cancer_mortality")

SCP_ROOT = "https://statecancerprofiles.cancer.gov"
INCD_URL = f"{SCP_ROOT}/incidencerates/index.php"
DEATH_URL = f"{SCP_ROOT}/deathrates/index.php"
INCD_PAGE = f"{SCP_ROOT}/incidencerates/index.php"
DEATH_PAGE = f"{SCP_ROOT}/deathrates/index.php"

# The form's `cancer` list (code -> label), in form order.
SITES: dict[str, str] = {
    "001": "All Cancer Sites",
    "071": "Bladder",
    "076": "Brain & ONS",
    "055": "Breast (Female)",
    "400": "Breast (Female in situ)",
    "057": "Cervix",
    "516": "Childhood (Ages <15, All Sites)",
    "515": "Childhood (Ages <20, All Sites)",
    "020": "Colon & Rectum",
    "017": "Esophagus",
    "072": "Kidney & Renal Pelvis",
    "090": "Leukemia",
    "035": "Liver & Bile Duct",
    "047": "Lung & Bronchus",
    "053": "Melanoma of the Skin",
    "086": "Non-Hodgkin Lymphoma",
    "003": "Oral Cavity & Pharynx",
    "061": "Ovary",
    "040": "Pancreas",
    "066": "Prostate",
    "018": "Stomach",
    "080": "Thyroid",
    "058": "Uterus (Corpus & Uterus, NOS)",
}
INCIDENCE_ONLY_SITES = frozenset({"400"})
RACES: dict[str, str] = {
    "00": "All Races (includes Hispanic)",
    "07": "White (Non-Hispanic)",
    "28": "Black (Non-Hispanic)",
    "38": "Amer. Indian / AK Native (Non-Hispanic)",
    "48": "Asian / Pacific Islander (Non-Hispanic)",
    "05": "Hispanic (any race)",
}
SEXES: dict[str, str] = {"0": "Both Sexes", "1": "Males", "2": "Females"}
FEMALE_ONLY_SITES = frozenset({"055", "400", "057", "058", "061"})
MALE_ONLY_SITES = frozenset({"066"})
AGES: dict[str, str] = {"001": "All Ages", "016": "<15", "015": "<20"}
SITE_AGE = {"516": "016", "515": "015"}
STAGES: dict[str, str] = {"999": "All Stages", "211": "Late Stage (Regional & Distant)"}
LATE_STAGE_SITES = frozenset(
    {
        "071",
        "076",
        "055",
        "057",
        "020",
        "017",
        "072",
        "035",
        "047",
        "053",
        "086",
        "003",
        "061",
        "040",
        "066",
        "018",
        "080",
        "058",
    }
)

REPORT_TITLE = {
    "incd": "Incidence Rate Report for Georgia by County",
    "death": "Death Rate Report for Georgia by County",
}


def sexes_for(site: str) -> list[str]:
    if site in FEMALE_ONLY_SITES:
        return ["2"]
    if site in MALE_ONLY_SITES:
        return ["1"]
    return list(SEXES)


def combos(kind: str) -> list[dict[str, str]]:
    """Every form-valid combination for ``kind`` ("incd" or "death")."""
    out = []
    for site in SITES:
        if kind == "death" and site in INCIDENCE_ONLY_SITES:
            continue
        stages = (
            (["999", "211"] if site in LATE_STAGE_SITES else ["999"])
            if kind == "incd"
            else [None]
        )
        for race in RACES:
            for sex in sexes_for(site):
                for stage in stages:
                    c = {
                        "cancer": site,
                        "race": race,
                        "sex": sex,
                        "age": SITE_AGE.get(site, "001"),
                    }
                    if stage:
                        c["stage"] = stage
                    out.append(c)
    return out


def file_name(kind: str, c: dict[str, str]) -> str:
    name = f"{kind}_c{c['cancer']}_r{c['race']}_s{c['sex']}_a{c['age']}"
    if kind == "incd":
        name += f"_st{c['stage']}"
    return name + ".csv"


def query_url(kind: str, c: dict[str, str]) -> str:
    """The verbatim request URL (the site's own parameter order)."""
    base = INCD_URL if kind == "incd" else DEATH_URL
    q = (
        f"stateFIPS=13&areatype=county&cancer={c['cancer']}&race={c['race']}"
        f"&sex={c['sex']}&age={c['age']}"
    )
    if kind == "incd":
        q += f"&stage={c['stage']}"
    q += f"&year=0&type={kind}&output=1"
    return f"{base}?{q}"


def read_report(path: Path) -> dict:
    """Parse a saved report enough to check and summarize it."""
    text = path.read_bytes().decode("utf-8")
    lines = text.splitlines()
    nonblank = [ln for ln in lines if ln.strip()]
    hdr = next((i for i, ln in enumerate(lines) if ln.startswith("County,FIPS")), None)
    rows = []
    if hdr is not None:
        for ln in lines[hdr + 1 :]:
            if not ln.strip():
                break
            rows.append(ln)
    counties = [r for r in rows if re.search(r'",13\d{3},', r) and '",13000,' not in r]
    suppressed = re.compile(r'",\d{5},[^,]*,(?:[^,]*,)?\* ,')
    county_rate_shown = [r for r in counties if not suppressed.search(r)]
    state = [r for r in rows if '",13000,' in r]
    return {
        "title": nonblank[0] if nonblank else "",
        "subtitle": " | ".join(nonblank[1:3]) if len(nonblank) > 2 else "",
        "header_found": hdr is not None,
        "rows": len(rows),
        "counties": len(counties),
        "counties_with_rate": len(county_rate_shown),
        "state_suppressed": bool(state) and bool(suppressed.search(state[0])),
    }


def fetch(kind: str, out: Path, force: bool) -> None:
    sess = dl.session()
    todo = combos(kind)
    logger.info("%s: %d form-valid combinations", kind, len(todo))
    for i, c in enumerate(todo, 1):
        dest = out / file_name(kind, c)
        if dest.exists() and dest.stat().st_size > 0 and not force:
            continue
        dl.download(sess, query_url(kind, c), dest, force=True)
        info = read_report(dest)
        if info["title"] != REPORT_TITLE[kind] or not info["header_found"]:
            dest.unlink()
            raise RuntimeError(
                f"{dest.name}: not a {kind} report (title {info['title']!r})"
            )
        if i % 25 == 0:
            logger.info("%s: %d/%d", kind, i, len(todo))


def summarize(kind: str, out: Path) -> list[str]:
    """Provenance notes: counts, fully suppressed combinations, label uniqueness."""
    infos = {p.name: read_report(p) for p in sorted(out.glob(f"{kind}_*.csv"))}
    if not infos:
        return []
    subtitles = collections.Counter(v["subtitle"] for v in infos.values())
    dupes = [s for s, n in subtitles.items() if n > 1]
    if dupes:
        raise RuntimeError(
            f"{kind}: {len(dupes)} report titles repeat (coerced combos?): {dupes[:3]}"
        )
    county_counts = collections.Counter(v["counties"] for v in infos.values())
    empty = sorted(k for k, v in infos.items() if v["counties_with_rate"] == 0)
    no_state = sorted(k for k in empty if infos[k]["state_suppressed"])
    notes = [
        f"{len(infos)} files; each title/subtitle pair is unique (no request was "
        "silently coerced to another combination).",
        "County rows per file: "
        + ", ".join(
            f"{n} counties in {m} files" for n, m in sorted(county_counts.items())
        )
        + ". Each file also has a Georgia (13000) and a US (00000) row.",
        f"{len(empty)} files have every county rate suppressed (`*`: fewer than 16 "
        "cases in the area-sex-race cell over the 5 years, count shown as `3 or "
        "fewer` per year): kept as served (the US row, and in some the state "
        "row, still carry data). They are: "
        + (", ".join(f"`{e}`" for e in empty) if empty else "none")
        + ".",
        f"{len(no_state)} of them also have the Georgia row suppressed (no "
        "Georgia figure at all): "
        + (", ".join(f"`{e}`" for e in no_state) if no_state else "none")
        + ".",
    ]
    return notes


def legend_note(kind: str) -> str:
    sites = {
        k: v
        for k, v in SITES.items()
        if not (kind == "death" and k in INCIDENCE_ONLY_SITES)
    }
    parts = [
        "File-name code legend (the URL's own codes): `c` cancer site "
        + "; ".join(f"{k} {v}" for k, v in sites.items()),
        "`r` race/ethnicity " + "; ".join(f"{k} {v}" for k, v in RACES.items()),
        "`s` sex " + "; ".join(f"{k} {v}" for k, v in SEXES.items()),
        "`a` age " + "; ".join(f"{k} {v}" for k, v in AGES.items()),
    ]
    if kind == "incd":
        parts.append("`st` stage " + "; ".join(f"{k} {v}" for k, v in STAGES.items()))
    return ". ".join(parts) + "."


COMBO_NOTE = (
    "Combinations are the ones the site's form allows (its `/j/*Defines.js` and "
    "update functions, checked 2026-10-23): sex-specific sites only in their own "
    "sex (female: 055, 400, 057, 058, 061; male: 066); childhood only in its own "
    "age group (516 -> 016, 515 -> 015); all other sites all ages (001)."
)


def cancer_incidence(force: bool) -> None:
    out = SUB_DIR / "cancer_incidence"
    fetch("incd", out, force)
    dl.write_provenance(
        out,
        topic="health/cancer/cancer_incidence",
        script=SCRIPT,
        sources=[
            dl.Source(
                "incd_*.csv",
                "NCI/CDC State Cancer Profiles, Incidence Rate Report for Georgia "
                "by County (CSV export), one file per cancer site x race/ethnicity "
                "x sex x stage, latest 5-year average. URL template shown with the "
                "codes of `incd_c001_r00_s0_a001_st999.csv`; each file's codes are "
                "in its name",
                query_url(
                    "incd",
                    {
                        "cancer": "001",
                        "race": "00",
                        "sex": "0",
                        "age": "001",
                        "stage": "999",
                    },
                ),
                method="scripted fetch",
            )
        ],
        landing_page=INCD_PAGE,
        coverage=(
            "Georgia, its 159 counties and the US comparator row; 2019-2023 "
            "pooled (the only county window served); age-adjusted rates per "
            "100,000 with 95% CIs, average annual counts, 5-year trend or "
            "late-stage share"
        ),
        citation=(
            "National Cancer Institute and Centers for Disease Control and "
            "Prevention, State Cancer Profiles (statecancerprofiles.cancer.gov). "
            "Georgia rows: SEER November 2025 submission."
        ),
        notes=[
            COMBO_NOTE,
            "Stage 211 (late stage) exists only for the 18 sites in the form's "
            "`selected_for_stage_late_data` (not all sites 001, breast in situ "
            "400, childhood 516/515 or leukemia 090). A late-stage file has the "
            "column `Percent of Cases with Late Stage` in place of the trend "
            "columns.",
            legend_note("incd"),
            "Publisher anomaly seen at the first pull (2026-10-24): in every "
            "childhood <20 (515) incidence file the Georgia and county rows "
            "(rate, 95% CI, average annual count) are identical to the matching "
            "childhood <15 (516) file, while the US row, the CI*Rank and the trend "
            "columns differ. Treat the Georgia 515 incidence figures as suspect.",
            *summarize("incd", out),
            "Files are saved byte for byte. The server declares `charset=iso-8859-1`, "
            "but the bytes are valid UTF-8 (the only non-ASCII text is an en dash in "
            "a footnote): read them as UTF-8. The `Created by ... on` footnote "
            "carries the retrieval time.",
        ],
    )


def cancer_mortality(force: bool) -> None:
    out = SUB_DIR / "cancer_mortality"
    fetch("death", out, force)
    dl.write_provenance(
        out,
        topic="health/cancer/cancer_mortality",
        script=SCRIPT,
        sources=[
            dl.Source(
                "death_*.csv",
                "NCI/CDC State Cancer Profiles, Death Rate Report for Georgia by "
                "County (CSV export), one file per cancer site x race/ethnicity x "
                "sex, latest 5-year average. URL template shown with the codes of "
                "`death_c001_r00_s0_a001.csv`; each file's codes are in its name",
                query_url(
                    "death", {"cancer": "001", "race": "00", "sex": "0", "age": "001"}
                ),
                method="scripted fetch",
            )
        ],
        landing_page=DEATH_PAGE,
        coverage=(
            "Georgia, its 159 counties and the US comparator row; 2020-2024 "
            "pooled (the only county window served); age-adjusted death rates per "
            "100,000 with 95% CIs, average annual counts, 5-year trend, Healthy "
            "People objective flag"
        ),
        citation=(
            "National Cancer Institute and Centers for Disease Control and "
            "Prevention, State Cancer Profiles (statecancerprofiles.cancer.gov); "
            "death data from the NCHS National Vital Statistics System."
        ),
        notes=[
            COMBO_NOTE,
            "The mortality form has no female breast in situ (400): 22 sites.",
            legend_note("death"),
            *summarize("death", out),
            "Files are saved byte for byte. The server declares `charset=iso-8859-1`, "
            "but the bytes are valid UTF-8 (the only non-ASCII text is an en dash in "
            "a footnote): read them as UTF-8. The `Created by ... on` footnote "
            "carries the retrieval time.",
        ],
    )


RUNNERS = {"cancer_incidence": cancer_incidence, "cancer_mortality": cancer_mortality}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--topics", help=f"comma list of {TOPICS}")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    for topic in dl.parse_topics(args.topics, TOPICS):
        RUNNERS[topic](args.force)


if __name__ == "__main__":
    main()

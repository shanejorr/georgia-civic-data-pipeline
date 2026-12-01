"""Download GOEWS (formerly GOSA) files into bronze.

One downloader for the ``education/gosa`` sub_topic. It reads the GOEWS
Downloadable Data page (``SOURCE_URL``), maps each file link for school years
ending ``MIN_YEAR`` or later to the bronze directory and file name the
transforms expect (``RULES``), and then, for each mapped link:

- **new** (bronze holds no file for that dataset and year): downloads it;
- **unchanged** (held, and ``_fetch_log.json`` shows it came from this exact
  link): nothing is fetched;
- **candidate** (held, but logged under a different link or not logged at
  all): fetches the publisher's copy and compares bytes. Identical is logged
  as verified. Different is reported as **revised** and the held file is
  kept, unless the run passes ``--replace-revised``.

A GOEWS file name carries the time the file was generated
(``ACT_2024-25_Highest_2026-02-19_00_31_45.csv``), so a reissued year shows
up as a changed link, which is what makes it a candidate.

**File names.** Bronze keeps this sub_topic's own names, not the publisher's:
``<stem>_<year>.<ext>``, where ``<year>`` is the school year's ending year
(2025 = school year 2024-25) and ``<ext>`` is the publisher's, lowercased.
The transforms read those names, so ``RULES`` is the single place that knows
both spellings.

**Out of scope.** Links for school years before ``MIN_YEAR`` are ignored:
those files were acquired by hand before provenance was recorded, and the
publisher's older names and hosts are irregular. A link from ``MIN_YEAR`` on
that matches neither ``RULES`` nor ``NOT_HELD`` is printed as UNMAPPED and
the run exits 1 after doing everything else: it is either a renamed
publisher file (add or widen a rule, or new data is silently missed) or a
dataset the platform does not build (add it to ``NOT_HELD``).

Fetching is read-only and paced (one request per second per host). Every
fetch or verification is recorded in ``_fetch_log.json`` beside this script
(tracked in git, so both machines and the refresh pull request see it), and
each touched directory's ``_provenance.md`` is rewritten from it.

**After a run that changed bronze**, the freshness gate
(``scripts/check_bronze_freshness.py``) reports the new or replaced files
until ``/bronze-data-structure`` is re-run for each directory.

Usage:
    uv run python -m src.etl.education.gosa.download --plan     # fetch nothing
    uv run python -m src.etl.education.gosa.download
    uv run python -m src.etl.education.gosa.download --topics act_scores attendance
    uv run python -m src.etl.education.gosa.download --replace-revised
"""

from __future__ import annotations

import argparse
import logging
import re
import sys
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

from src.etl.education import _download as dl
from src.etl.education.gosa import SOURCE_URL

logger = logging.getLogger(__name__)

BRONZE_ROOT = Path("data/bronze/education/gosa")
FETCH_LOG = Path("src/etl/education/gosa/_fetch_log.json")
SCRIPT = "src/etl/education/gosa/download.py"
FILE_HOST = "download.gosa.ga.gov"
MIN_YEAR = 2023

_SY = r"(?P<sy>\d{4})-\d{2}"  # 2024-25: the school year; its ending year is +1


@dataclass(frozen=True)
class Rule:
    """A publisher file-name pattern and where its file lives in bronze.

    Named groups give the year: ``sy`` (first year of a ``YYYY-YY`` school
    year), ``y4`` (a four-digit ending/fiscal/report year) or ``fy2`` (a
    two-digit fiscal year); ``fam`` is a district/school/state family word,
    lowercased into ``name``.
    """

    pattern: str
    directory: str
    name: str  # format string over {y} and {fam}

    def match(self, basename: str) -> tuple[int, str] | None:
        m = re.match(self.pattern, basename, flags=re.IGNORECASE)
        if not m:
            return None
        groups = m.groupdict()
        if groups.get("sy"):
            year = int(groups["sy"]) + 1
        elif groups.get("y4"):
            year = int(groups["y4"])
        else:
            year = 2000 + int(groups["fy2"])
        fam = (groups.get("fam") or "").lower()
        return year, self.name.format(y=year, fam=fam)


def _simple(prefix: str, directory: str, stem: str | None = None) -> Rule:
    """``<prefix>_<YYYY-YY>_...`` -> ``<stem>_<year>`` (stem = the directory)."""
    return Rule(rf"^{prefix}_?{_SY}_", directory, f"{stem or directory}_{{y}}")


_EDU = "educator_qualifications"
_GM = "georgia_milestones"

RULES: tuple[Rule, ...] = (
    Rule(rf"^ACT_{_SY}_Highest_", "act_scores", "act_scores_{y}"),
    _simple("AP", "advanced_placement_scores", "advanced_placement_ap_scores"),
    _simple("Attendance", "attendance"),
    _simple("CERTIFIED_PERSONNEL", "certified_personnel"),
    Rule(
        r"^(?P<y4>\d{4})_directly_certified_(?P<fam>district|school)\.",
        "direct_certification",
        "direct_certification_{fam}_{y}",
    ),
    _simple("7-12_Dropouts", "dropout_rate_7_12"),
    _simple("9-12_Dropouts", "dropout_rate_9_12"),
    Rule(
        rf"^EDUCATOR_{_SY}_Emergency_",
        f"{_EDU}_emergency_and_provisional_credentials",
        f"{_EDU}_emergency_and_provisional_credentials_{{y}}",
    ),
    Rule(
        rf"^EDUCATOR_{_SY}_Inexperienced_",
        f"{_EDU}_inexperienced_teachers_leaders",
        f"{_EDU}_inexperienced_teachers_leaders_{{y}}",
    ),
    Rule(
        rf"^EDUCATOR_{_SY}_Out_of_Field_",
        f"{_EDU}_out_of_field_teachers",
        f"{_EDU}_out_of_field_teachers_{{y}}",
    ),
    Rule(
        r"^EL_EXIT_RATES?_(?P<fam>DISTRICT|STATE)_LEVEL_(?P<y4>\d{4})_",
        "english_learner_exit_rate",
        "{fam}_FY{y}",
    ),
    _simple("Enrollment_by_Grade", "enrollment_by_grade_level"),
    _simple("Enrollment_by_Subgroup_Metrics", "enrollment_by_subgroup_programs"),
    Rule(
        r"^(?P<fam>District|School)_FESR_FY(?P<fy2>\d{2})_for_Display\.",
        "financial_efficiency_star_rating",
        "financial_efficiency_star_rating_fesr_{fam}_{y}",
    ),
    Rule(
        rf"^GAA_{_SY}__GA_TST_AGGR_",
        "georgia_alternate_assessment",
        "georgia_alternate_assessment_gaa_{y}",
    ),
    Rule(
        rf"^EOC_by_GRADE_{_SY}__",
        f"{_GM}_end_of_course_by_grade_level",
        f"{_GM}_end_of_course_eoc_assessment_by_grade_{{y}}",
    ),
    Rule(
        r"^EOC_LEXILE_(?P<y4>\d{4})_",
        f"{_GM}_end_of_course_lexile",
        f"{_GM}_end_of_course_eoc_lexile_scores_{{y}}",
    ),
    Rule(
        rf"^EOG_by_GRADE_{_SY}__",
        f"{_GM}_end_of_grade_by_grade_level",
        f"{_GM}_end_of_grade_eog_assessment_by_grade_{{y}}",
    ),
    Rule(
        r"^EOG_LEXILE_(?P<y4>\d{4})_",
        f"{_GM}_end_of_grade_lexile",
        f"{_GM}_end_of_grade_eog_lexile_scores_{{y}}",
    ),
    _simple("Graduation_Rate", "graduation_rate_4_year_cohort"),
    _simple("HS_Completer_Credentials", "high_school_completers"),
    _simple("HOPE_ELIGIBLE", "hope_eligible_graduates"),
    Rule(
        r"^C11_(?P<y4>\d{4})_\d{4}_",
        "postsecondary_c11",
        "postsecondary_c_11_report_{y}",
    ),
    Rule(
        r"^C12_(?P<y4>\d{4})_\d{4}_",
        "postsecondary_c12",
        "postsecondary_c_12_report_{y}",
    ),
    _simple("Retained_K-12", "retained_students"),
    _simple("REVENUES_AND_EXPENDITURES", "revenues_and_expenditures"),
    _simple("Salaries_and_Benefits", "salaries_and_benefits"),
    Rule(rf"^SAT_{_SY}_Highest_", "sat_scores_highest", "sat_scores_highest_{y}"),
    Rule(rf"^SAT_{_SY}_Recent_", "sat_scores_recent", "sat_scores_recent_{y}"),
    Rule(
        r"^(?P<y4>\d{4})_(?P<fam>district|school)_mobility_for_display\.",
        "student_mobility_rate",
        "student_mobility_rates_{fam}_{y}",
    ),
)

# Publisher files the platform does not build a topic from. Listing them keeps
# them out of the UNMAPPED report, so that report only ever names a surprise.
NOT_HELD: tuple[tuple[str, str], ...] = (
    (r"^5-Year_Graduation_Rate_", "five-year cohort graduation rate"),
    (rf"^EOC_{_SY}__GA_TST_AGGR_", "Milestones EOC, all grades combined"),
    (rf"^EOG_{_SY}__GA_TST_AGGR_", "Milestones EOG, all grades combined"),
    (r"^\d{4}_(District|School)_Level_PPE\.", "per-pupil expenditure workbook"),
)


class _Hrefs(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag, attrs):
        href = dict(attrs).get("href")
        if tag == "a" and href:
            self.hrefs.append(href.strip())


def file_links(html: str) -> list[str]:
    """Every distinct ``download.gosa.ga.gov`` link on the page, in order."""
    parser = _Hrefs()
    parser.feed(html)
    seen: dict[str, None] = {}
    for href in parser.hrefs:
        if urlparse(href).netloc.lower() == FILE_HOST:
            seen.setdefault(href, None)
    return list(seen)


def _folder_year(url: str) -> int | None:
    first = urlparse(url).path.strip("/").split("/")[0]
    return int(first) if re.fullmatch(r"\d{4}", first) else None


def classify(url: str) -> tuple[str, int, str] | str | None:
    """``(directory, year, local file name)`` for a mapped link; a reason
    string for a link deliberately not held; None for a surprise."""
    basename = unquote(urlparse(url).path.rsplit("/", 1)[-1])
    ext = Path(basename).suffix.lower()
    for rule in RULES:
        hit = rule.match(basename)
        if hit:
            year, name = hit
            return rule.directory, year, f"{name}{ext}"
    for pattern, reason in NOT_HELD:
        if re.match(pattern, basename, flags=re.IGNORECASE):
            return reason
    return None


def held_file(directory: Path, name: str) -> Path | None:
    """The held file for a local name, whatever its extension (a year's file
    has been published as .csv, .xls and .xlsx at different times)."""
    stem = Path(name).stem
    matches = sorted(
        p for p in directory.glob(f"{stem}.*") if p.suffix.lower() != ".part"
    )
    return matches[0] if matches else None


def plan(
    links: list[str],
    log: dl.FetchLog,
    *,
    root: Path = BRONZE_ROOT,
    topics: set[str] | None = None,
) -> tuple[list[dl.Action], list[str]]:
    """Set the page's links beside bronze. Returns ``(actions, unmapped)``."""
    actions: list[dl.Action] = []
    unmapped: list[str] = []
    for url in links:
        folder = _folder_year(url)
        if folder is None or folder < MIN_YEAR:
            continue
        target = classify(url)
        if target is None:
            unmapped.append(url)
            continue
        if isinstance(target, str):
            continue
        directory, year, name = target
        if year < MIN_YEAR or (topics and directory not in topics):
            continue
        held = held_file(root / directory, name)
        dest = held or root / directory / name
        key = dest.relative_to(root).as_posix()
        kind = dl.NEW if held is None else log.state(key, url)
        actions.append(dl.Action(kind, url, dest, key, year))
    return actions, unmapped


def write_provenance_files(log: dl.FetchLog, root: Path = BRONZE_ROOT) -> int:
    written = 0
    for directory in sorted(p for p in root.iterdir() if p.is_dir()):
        written += dl.write_provenance(
            directory,
            topic=f"education/gosa/{directory.name}",
            script=SCRIPT,
            landing_page=SOURCE_URL,
            log=log,
            root=root,
            notes=(
                "**File names**: bronze names are this sub_topic's own "
                "(`<stem>_<school year ending year>.<ext>`); the publisher's "
                "name is the last part of each URL above.",
            ),
        )
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--plan", action="store_true", help="show the plan; fetch no files"
    )
    parser.add_argument("--topics", nargs="+", help="limit to these bronze directories")
    parser.add_argument(
        "--verify-held",
        action="store_true",
        help="only compare held files with the publisher's; download nothing new",
    )
    parser.add_argument(
        "--replace-revised",
        action="store_true",
        help="replace a held file whose publisher copy differs (changes bronze)",
    )
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

    known = {rule.directory for rule in RULES}
    topics = set(args.topics) if args.topics else None
    if topics and topics - known:
        parser.error(f"unknown directories: {sorted(topics - known)}")

    client = dl.Client()
    log = dl.FetchLog(FETCH_LOG)
    links = file_links(client.text(SOURCE_URL))
    if not links:
        print(f"No {FILE_HOST} links on {SOURCE_URL}: the page has changed.")
        return 1
    actions, unmapped = plan(links, log, topics=topics)
    if args.plan:
        print(dl.summarize(actions, planned=True))
    else:
        dl.apply(
            actions,
            client,
            log,
            replace_revised=args.replace_revised,
            verify_only=args.verify_held,
        )
        written = write_provenance_files(log)
        print(dl.summarize(actions, planned=False))
        print(f"\n_provenance.md rewritten in {written} directories")
    if unmapped:
        print(
            f"\nUNMAPPED: {len(unmapped)} link(s) from {MIN_YEAR} on match no rule. "
            "A renamed publisher file needs its RULES entry widened; a dataset "
            "the platform does not build goes in NOT_HELD."
        )
        for url in unmapped:
            print(f"  {url}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

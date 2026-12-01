"""Download Georgia Insights (GaDOE) files into bronze.

One downloader for the ``education/georgiainsights`` sub_topic. GaDOE lists
its files on the Data Downloads page (``SOURCE_URL``), which is an embedded
Power BI table: a script cannot read it. The files themselves are plain
static files in GaDOE's public file store (``FILE_STORE``), at
``<menu path>/<file name>``. So this downloader works from file names:

- **Predictable families** (``FAMILIES``): datasets whose file name is a fixed
  pattern over the year. For each, the downloader asks the file store whether
  the files for the years after the latest held year exist, and downloads the
  ones that do. For the latest held year it also checks for a reissue:
  ``_fetch_log.json`` records each file's ``Last-Modified``; when the store's
  differs (or the file was never logged) the publisher's copy is fetched and
  compared. Identical is logged as verified; different is reported as
  **revised** and the held file is kept unless the run passes
  ``--replace-revised``. GaDOE does reissue files (the 2026 EOG files were
  first posted without ELA scores).
- **Everything else** (``MANUAL``): the CCRPI indicator files and the Student
  Growth Model files carry a publication date in their names, and the
  students-with-disabilities enrollment report is an interactive GaDOE
  report. Nothing can predict those names. Read the link off the Data
  Downloads page in a browser and pass it to ``--url`` with ``--topic``; the
  file is then fetched, logged and given provenance like any other.

**A name that changes is invisible to this script.** If GaDOE renames a
family's files (it has: WIDA ACCESS in 2024, the EOC files in 2026), the next
year's predicted name simply never appears. The monthly source check flags a
family whose next file is overdue; then read the new name off the Data
Downloads page, fetch it with ``--url``, and update the family's ``name``.

**File names.** Bronze keeps the publisher's file names unchanged; the
transforms parse years out of them.

Fetching is read-only and paced (one request per second per host). Only exact
file URLs are requested; the file store is never listed or crawled. Every
fetch or verification is recorded in ``_fetch_log.json`` beside this script
(tracked in git), and each touched directory's ``_provenance.md`` is
rewritten from it.

**After a run that changed bronze**, the freshness gate
(``scripts/check_bronze_freshness.py``) reports the new or replaced files
until ``/bronze-data-structure`` is re-run for each directory.

Usage:
    uv run python -m src.etl.education.georgiainsights.download --plan
    uv run python -m src.etl.education.georgiainsights.download
    uv run python -m src.etl.education.georgiainsights.download --topics wida_access
    uv run python -m src.etl.education.georgiainsights.download \\
        --topic ccrpi_progress --url "https://stgadoegidatadownloads.blob.core.windows.net/..."
    uv run python -m src.etl.education.georgiainsights.download --replace-revised
"""

from __future__ import annotations

import argparse
import datetime as dt
import logging
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

from src.etl.education import _download as dl

logger = logging.getLogger(__name__)

SOURCE_URL = "https://georgiainsights.gadoe.org/data-downloads/"
FILE_STORE = "https://stgadoegidatadownloads.blob.core.windows.net/datadownloads/"
BRONZE_ROOT = Path("data/bronze/education/georgiainsights")
FETCH_LOG = Path("src/etl/education/georgiainsights/_fetch_log.json")
SCRIPT = "src/etl/education/georgiainsights/download.py"

_ENROLL = "Student Demographics"
_GM = "Student Performance/Georgia Milestones"
_LEVELS = ("School", "State", "System")
_FTE = ("District", "School")


@dataclass(frozen=True)
class Family:
    """A dataset whose file name is a fixed pattern over the year.

    ``name`` is a format string over ``{y}`` (the platform's year: a school
    year's ending year, which is also GaDOE's fiscal year), ``{y0}`` (the
    year before) and ``{v}`` (each of ``variants``). ``held`` is a regex that
    finds this family's files in the bronze directory, group 1 the year; it
    is deliberately looser than ``name`` so earlier spellings still count as
    held years.
    """

    key: str
    directory: str
    menu_path: str
    name: str
    held: str
    variants: tuple[str, ...] = ("",)

    def file_name(self, year: int, variant: str) -> str:
        return self.name.format(y=year, y0=year - 1, v=variant)

    def url(self, year: int, variant: str) -> str:
        path = f"{self.menu_path}/{self.file_name(year, variant)}"
        return FILE_STORE + quote(path)

    def held_years(self, root: Path) -> set[int]:
        directory = root / self.directory
        if not directory.is_dir():
            return set()
        years = set()
        for path in directory.iterdir():
            m = re.search(self.held, path.name)
            if m:
                years.add(int(m.group(1)))
        return years


FAMILIES: tuple[Family, ...] = (
    Family(
        "attendance_dashboard",
        "attendance_dashboard",
        "Whole Child/Attendance Dashboard",
        "Attendance Dashboard Data - {y}.xlsx",
        r"^Attendance Dashboard Data - (\d{4})\.xlsx$",
    ),
    Family(
        "ccrpi_climate_star_rating",
        "ccrpi_climate_star_rating",
        "Accountability/CCRPI/Climate Star Rating",
        "{y} School Climate Star Ratings.xlsx",
        r"^(\d{4}) .*Star Rating",
    ),
    Family(
        "enrollment_by_grade_october",
        "enrollment_by_grade",
        f"{_ENROLL}/Enrollment October/Grade",
        "FTE Enrollment by Grade Fiscal Year{y}-1 {v}.csv",
        r"^FTE Enrollment by Grade Fiscal Year(\d{4})-1 ",
        _FTE,
    ),
    Family(
        "enrollment_by_grade_march",
        "enrollment_by_grade",
        f"{_ENROLL}/Enrollment March/Grade",
        "FTE Enrollment by Grade Fiscal Year{y}-3 {v}.csv",
        r"^FTE Enrollment by Grade Fiscal Year(\d{4})-3 ",
        _FTE,
    ),
    Family(
        "enrollment_march_gender_race_ethnicity",
        "enrollment_march_gender_race_ethnicity",
        f"{_ENROLL}/Enrollment March/Gender Race Ethnicity",
        "FTE Enrollment by Race_Ethnicity and Gender Fiscal Year{y}-3 {v}.csv",
        r"Fiscal Year(\d{4})-3 ",
        _FTE,
    ),
    Family(
        "enrollment_october_gender_race_ethnicity",
        "enrollment_october_gender_race_ethnicity",
        f"{_ENROLL}/Enrollment October/Gender Race Ethnicity",
        "FTE Enrollment by Race_Ethnicity and Gender Fiscal Year{y}-1 {v}.csv",
        r"Fiscal Year(\d{4})-1 ",
        _FTE,
    ),
    Family(
        "free_reduced_lunch",
        "free_reduced_lunch",
        f"{_ENROLL}/Free Reduced Lunch",
        "Free Reduced Lunch (FRL) Fiscal Year{y} {v}.csv",
        r"Fiscal Year(\d{4}) ",
        _FTE,
    ),
    Family(
        "georgia_milestones_end_of_course",
        "georgia_milestones_end_of_course",
        f"{_GM}/End of Course",
        "{y0}-{y}-EOC-{v}-Level.xlsx",
        # Full-year files only: "2025-2026-EOC-", "Full-Year-2024-2025-",
        # "Full_Year_2023-2024_". Winter and Spring files are other releases.
        r"^(?:Full[-_ ]Year[-_ ])?\d{4}-(\d{4})[-_ ]",
        _LEVELS,
    ),
    Family(
        "georgia_milestones_end_of_grade",
        "georgia_milestones_end_of_grade",
        f"{_GM}/End of Grade",
        "Spring-{y}-EOG-{v}-Level-All-Grades.xlsx",
        r"^Spring[ _-](\d{4})",
        _LEVELS,
    ),
    Family(
        "pathway_graduation_rate",
        "pathway_graduation_rate",
        "CTAE/Pathway Grad Rate",
        "{y} Pathways Graduation Rates.xlsx",
        r"^(\d{4}) Pathways Graduation Rates",
    ),
    Family(
        "wida_access",
        "wida_access",
        "Student Performance/WIDA ACCESS",
        "WIDA-ACCESS-{y}-State-Results.xlsx",
        r"ACCESS[-_ ](?:for[-_ ]ELLs[-_ ])?(\d{4})",
    ),
)

# Directories (or parts of one) no family covers: fetch by --url.
MANUAL: dict[str, str] = {
    "ccrpi_content_mastery": "file names carry a publication date",
    "ccrpi_graduation_rate": "several differently named files a year",
    "ccrpi_progress": "file names carry a publication date",
    "ccrpi_readiness": "file names carry a publication date",
    "ccrpi_scoring_by_component": "file names carry a publication date",
    "enrollment_october_disability": (
        "an interactive GaDOE report, exported by hand: "
        "https://oraapp.doe.k12.ga.us/ows-bin/owa/"
        "fte_pack_swd_enroll_pub.entry_form"
    ),
    "georgia_student_growth_model_end_of_course": "naming changed in 2023",
    "georgia_student_growth_model_end_of_grade": "naming changed in 2023",
}

DIRECTORIES = sorted({f.directory for f in FAMILIES} | set(MANUAL))


def max_year(today: dt.date) -> int:
    """The latest fiscal year a file could exist for: October counts for the
    school year that began this fall are fiscal year ``calendar year + 1``."""
    return today.year + 1


def plan(
    client: dl.Client,
    log: dl.FetchLog,
    *,
    today: dt.date,
    root: Path = BRONZE_ROOT,
    topics: set[str] | None = None,
) -> tuple[list[dl.Action], list[str]]:
    """Ask the file store about each family. Returns ``(actions, notes)``.

    One HEAD request per file asked about; nothing is downloaded here.
    """
    actions: list[dl.Action] = []
    notes: list[str] = []
    for family in FAMILIES:
        if topics and family.directory not in topics:
            continue
        held_years = family.held_years(root)
        if not held_years:
            notes.append(f"{family.key}: no held files found; skipped")
            continue
        latest = max(held_years)
        for year in range(latest, max_year(today) + 1):
            found_any = False
            for variant in family.variants:
                url = family.url(year, variant)
                dest = root / family.directory / family.file_name(year, variant)
                key = dest.relative_to(root).as_posix()
                last_modified = client.head(url)
                if last_modified is None:
                    if dest.exists():
                        notes.append(
                            f"{key}: held, but no longer at {url} "
                            "(renamed or moved by the publisher?)"
                        )
                    continue
                found_any = True
                if not dest.exists():
                    actions.append(dl.Action(dl.NEW, url, dest, key, year))
                    continue
                # No Last-Modified to compare ("") always means: compare bytes.
                kind = (
                    log.state(key, url, last_modified)
                    if last_modified
                    else dl.CANDIDATE
                )
                actions.append(dl.Action(kind, url, dest, key, year))
            if year == latest and not found_any:
                notes.append(
                    f"{family.key}: the {latest} files are held under names this "
                    "family's pattern does not produce, so a reissue cannot be "
                    "checked and a next-year name may not match either"
                )
            if year > latest and not found_any:
                break  # the next year is not out; later years will not be
    return actions, notes


def explicit(url: str, topic: str, *, root: Path = BRONZE_ROOT) -> dl.Action:
    """An action for one publisher link read off the Data Downloads page."""
    if not url.startswith(FILE_STORE):
        raise ValueError(f"--url must be a file under {FILE_STORE}")
    name = unquote(urlparse(url).path.rsplit("/", 1)[-1])
    dest = root / topic / name
    key = dest.relative_to(root).as_posix()
    m = re.search(r"(20\d{2})", name)
    kind = dl.CANDIDATE if dest.exists() else dl.NEW
    return dl.Action(kind, url, dest, key, int(m.group(1)) if m else 0)


def write_provenance_files(log: dl.FetchLog, root: Path = BRONZE_ROOT) -> int:
    written = 0
    for directory in sorted(p for p in root.iterdir() if p.is_dir()):
        written += dl.write_provenance(
            directory,
            topic=f"education/georgiainsights/{directory.name}",
            script=SCRIPT,
            landing_page=SOURCE_URL,
            log=log,
            root=root,
            notes=(
                "**File names**: unchanged from the publisher's.",
                "The Data Downloads page is an embedded Power BI table; the "
                "URLs above are the static files behind its links.",
            ),
        )
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument(
        "--plan", action="store_true", help="show the plan; download nothing"
    )
    parser.add_argument("--topics", nargs="+", help="limit to these bronze directories")
    parser.add_argument(
        "--url", action="append", help="an exact publisher file link to fetch"
    )
    parser.add_argument("--topic", help="the bronze directory --url files go into")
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

    topics = set(args.topics) if args.topics else None
    if topics and topics - set(DIRECTORIES):
        parser.error(f"unknown directories: {sorted(topics - set(DIRECTORIES))}")
    if args.url and (not args.topic or args.topic not in DIRECTORIES):
        parser.error(f"--url needs --topic, one of: {', '.join(DIRECTORIES)}")

    client = dl.Client()
    log = dl.FetchLog(FETCH_LOG)
    if args.url:
        try:
            actions = [explicit(url, args.topic) for url in args.url]
        except ValueError as exc:
            parser.error(str(exc))
        notes: list[str] = []
    else:
        actions, notes = plan(
            client, log, today=dt.datetime.now(dt.UTC).date(), topics=topics
        )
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
    for note in notes:
        print(f"NOTE {note}")
    if not args.url:
        print("\nNot covered by a file-name pattern; fetch with --url after reading")
        print(f"the link off {SOURCE_URL}:")
        for directory, why in MANUAL.items():
            if not topics or directory in topics:
                print(f"  {directory}: {why}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

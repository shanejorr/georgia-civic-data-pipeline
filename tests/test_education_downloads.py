"""GOSA and Georgia Insights bronze downloaders: mapping, planning, applying.

The HTTP boundary is a fake ``Client``; files are real temporary files.
"""

import datetime as dt
import hashlib
from pathlib import Path

import pytest

from src.etl.education import _download as dl
from src.etl.education.georgiainsights import download as gi
from src.etl.education.gosa import download as gosa

REPO = Path(__file__).resolve().parent.parent
BASE = "https://download.gosa.ga.gov"


class FakeClient:
    """``files``: url -> (bytes, Last-Modified). A URL not listed is a 404."""

    def __init__(self, files):
        self.files = files
        self.fetched = []
        self.heads = []

    def fetch(self, url):
        self.fetched.append(url)
        content, modified = self.files[url]
        return dl.Fetched(content, modified)

    def head(self, url):
        self.heads.append(url)
        return self.files[url][1] if url in self.files else None


@pytest.fixture
def log(tmp_path):
    return dl.FetchLog(tmp_path / "_fetch_log.json")


def held(root, relative, content=b"held"):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    return path


def tracked_bronze_dirs(sub_topic):
    """Bronze directories of a sub_topic, from the docs git tracks."""
    root = REPO / "data" / "bronze" / "education" / sub_topic
    return {p.parent.name for p in root.glob("*/bronze-data-structure.md")}


# --- GOSA: publisher name -> bronze directory and file name -------------------


@pytest.mark.parametrize(
    ("publisher_name", "expected"),
    [
        (
            "ACT_2024-25_Highest_2026-02-19_00_31_45.csv",
            ("act_scores", 2025, "act_scores_2025.csv"),
        ),
        (
            "AP_2023-24_2025-01-15_15_03_20.csv",
            (
                "advanced_placement_scores",
                2024,
                "advanced_placement_ap_scores_2024.csv",
            ),
        ),
        (
            "2025_directly_certified_district.xls",
            ("direct_certification", 2025, "direct_certification_district_2025.xls"),
        ),
        (
            "EL_EXIT_RATE_STATE_LEVEL_2024_Jan142024.csv",
            ("english_learner_exit_rate", 2024, "state_FY2024.csv"),
        ),
        (
            "EL_EXIT_RATES_DISTRICT_LEVEL_2025_2026-02-10_19_43_14.csv",
            ("english_learner_exit_rate", 2025, "district_FY2025.csv"),
        ),
        (
            "School_FESR_FY25_for_Display.xlsx",
            (
                "financial_efficiency_star_rating",
                2025,
                "financial_efficiency_star_rating_fesr_school_2025.xlsx",
            ),
        ),
        (
            "EOC_by_GRADE_2024-25__GA_TST_AGGR_2026-02-19_00_31_27.csv",
            (
                "georgia_milestones_end_of_course_by_grade_level",
                2025,
                "georgia_milestones_end_of_course_eoc_assessment_by_grade_2025.csv",
            ),
        ),
        (
            "EOG_LEXILE_2025_FEB192026.csv",
            (
                "georgia_milestones_end_of_grade_lexile",
                2025,
                "georgia_milestones_end_of_grade_eog_lexile_scores_2025.csv",
            ),
        ),
        (
            "C11_2025_2023_2026-02-19_00_27_20.csv",
            ("postsecondary_c11", 2025, "postsecondary_c_11_report_2025.csv"),
        ),
        (
            "REVENUES_AND_EXPENDITURES2024-25_2026-02-19_00_32_04.csv",
            ("revenues_and_expenditures", 2025, "revenues_and_expenditures_2025.csv"),
        ),
        (
            "SAT_2024-25_Recent_2026-03-10_12_35_30.csv",
            ("sat_scores_recent", 2025, "sat_scores_recent_2025.csv"),
        ),
        (
            "2025_school_mobility_for_display.XLSX",
            ("student_mobility_rate", 2025, "student_mobility_rates_school_2025.xlsx"),
        ),
        (
            "EDUCATOR_2024-25_Out_of_Field_2026-02-19_00_31_49.csv",
            (
                "educator_qualifications_out_of_field_teachers",
                2025,
                "educator_qualifications_out_of_field_teachers_2025.csv",
            ),
        ),
    ],
)
def test_gosa_classify_maps_publisher_names(publisher_name, expected):
    assert gosa.classify(f"{BASE}/2025/{publisher_name}") == expected


def test_gosa_classify_year_comes_from_the_name_not_the_folder():
    url = f"{BASE}/2024/ACT_2022-23_Highest_2025-01-15_09_21_13.csv"
    assert gosa.classify(url) == ("act_scores", 2023, "act_scores_2023.csv")


@pytest.mark.parametrize(
    "name",
    [
        "5-Year_Graduation_Rate_2023-24_2026-02-19_00_32_26.csv",
        "EOC_2024-25__GA_TST_AGGR_2026-02-19_00_31_27.csv",
        "2023_District_Level_PPE.xls",
    ],
)
def test_gosa_known_unheld_files_are_named_not_surprises(name):
    assert isinstance(gosa.classify(f"{BASE}/2025/{name}"), str)


def test_gosa_unknown_file_is_a_surprise():
    assert gosa.classify(f"{BASE}/2026/Teacher_Retention_2025-26.csv") is None


def test_gosa_rules_cover_exactly_the_bronze_directories():
    assert {r.directory for r in gosa.RULES} == tracked_bronze_dirs("gosa")


def test_gosa_file_links_keeps_only_the_file_host():
    html = (
        f'<a href="{BASE}/2025/a.csv">a</a><a href="{BASE}/2025/a.csv">again</a>'
        '<a href="https://goews.georgia.gov/about">about</a>'
        f'<a href=" {BASE}/2024/b.csv ">b</a>'
    )
    assert gosa.file_links(html) == [f"{BASE}/2025/a.csv", f"{BASE}/2024/b.csv"]


def test_gosa_plan_sorts_links_into_new_unchanged_candidate_and_unmapped(tmp_path, log):
    new = f"{BASE}/2026/ACT_2025-26_Highest_2027-02-01_00_00_00.csv"
    same = f"{BASE}/2025/ACT_2024-25_Highest_2026-02-19_00_31_45.csv"
    reissued = f"{BASE}/2024/Attendance_2023-24_2025-06-17_15_16_08.csv"
    old = f"{BASE}/2019/ACT_2018-19_Highest_x.csv"
    odd = f"{BASE}/2026/Something_New_2025-26.csv"
    held(tmp_path, "act_scores/act_scores_2025.csv")
    # Held under another extension: still the held file for that year.
    held(tmp_path, "attendance/attendance_2024.xls")
    log.record(
        "act_scores/act_scores_2025.csv",
        url=same,
        content=b"held",
        last_modified=None,
        how="scripted fetch",
    )
    log.record(
        "attendance/attendance_2024.xls",
        url=f"{BASE}/2024/Attendance_2023-24_2025-01-14_16_53_10.csv",
        content=b"held",
        last_modified=None,
        how="scripted fetch",
    )
    actions, unmapped = gosa.plan([new, same, reissued, old, odd], log, root=tmp_path)
    assert {(a.key, a.kind) for a in actions} == {
        ("act_scores/act_scores_2026.csv", dl.NEW),
        ("act_scores/act_scores_2025.csv", dl.UNCHANGED),
        ("attendance/attendance_2024.xls", dl.CANDIDATE),
    }
    assert unmapped == [odd]
    only, _ = gosa.plan([new, reissued], log, root=tmp_path, topics={"attendance"})
    assert [a.key for a in only] == ["attendance/attendance_2024.xls"]


# --- applying a plan ---------------------------------------------------------


def action(tmp_path, kind, name, url="https://files.test/x.csv"):
    dest = tmp_path / "topic" / name
    return dl.Action(kind, url, dest, f"topic/{name}", 2025)


def test_apply_downloads_new_and_verifies_identical(tmp_path, log):
    held(tmp_path, "topic/same.csv", b"same bytes")
    new = action(tmp_path, dl.NEW, "new.csv", "https://files.test/new.csv")
    same = action(tmp_path, dl.CANDIDATE, "same.csv", "https://files.test/same.csv")
    client = FakeClient({new.url: (b"fresh", "Mon"), same.url: (b"same bytes", "Tue")})
    dl.apply([new, same], client, log)
    assert (new.kind, same.kind) == (dl.DOWNLOADED, dl.VERIFIED)
    assert new.dest.read_bytes() == b"fresh"
    entry = log.get("topic/new.csv")
    assert entry["sha256"] == hashlib.sha256(b"fresh").hexdigest()
    assert entry["last_modified"] == "Mon" and entry["how"] == "scripted fetch"
    assert log.state("topic/same.csv", same.url) == dl.UNCHANGED
    assert dl.FetchLog(log.path).entries == log.entries  # written to disk


def test_apply_keeps_a_revised_file_and_remembers_the_difference(tmp_path, log):
    held(tmp_path, "topic/old.csv", b"held bytes")
    revised = action(tmp_path, dl.CANDIDATE, "old.csv")
    client = FakeClient({revised.url: (b"publisher bytes", "Wed")})
    dl.apply([revised], client, log)
    assert revised.kind == dl.REVISED
    assert revised.dest.read_bytes() == b"held bytes"
    assert log.state("topic/old.csv", revised.url) == dl.REVISED

    # The next run reports it without fetching again...
    again = action(tmp_path, dl.REVISED, "old.csv")
    dl.apply([again], client, log)
    assert client.fetched == [revised.url] and again.kind == dl.REVISED
    # ...until the run is told to take the publisher's copy.
    dl.apply([again], client, log, replace_revised=True)
    assert again.kind == dl.REPLACED
    assert again.dest.read_bytes() == b"publisher bytes"
    assert log.state("topic/old.csv", again.url) == dl.UNCHANGED


def test_apply_verify_only_leaves_new_files_alone(tmp_path, log):
    new = action(tmp_path, dl.NEW, "new.csv")
    client = FakeClient({new.url: (b"fresh", None)})
    dl.apply([new], client, log, verify_only=True)
    assert new.kind == dl.NEW and not new.dest.exists() and client.fetched == []
    assert "not downloaded" in dl.summarize([new], planned=False)


def test_provenance_lists_logged_files_and_counts_the_rest(tmp_path, log):
    held(tmp_path, "topic/old_2019.csv")
    held(tmp_path, "topic/differs.csv")
    new = action(tmp_path, dl.NEW, "new.csv", "https://files.test/new.csv")
    differs = action(tmp_path, dl.CANDIDATE, "differs.csv", "https://files.test/d.csv")
    client = FakeClient({new.url: (b"fresh", "Mon"), differs.url: (b"other", "Tue")})
    dl.apply([new, differs], client, log)
    wrote = dl.write_provenance(
        tmp_path / "topic",
        topic="education/demo/topic",
        script="script.py",
        landing_page="https://agency.test/data",
        log=log,
        root=tmp_path,
    )
    text = (tmp_path / "topic" / "_provenance.md").read_text()
    assert wrote
    assert "| new.csv | https://files.test/new.csv |" in text
    assert "differs.csv |" not in text  # the held copy is not the publisher's
    assert "**Files not listed above** (2)" in text
    # A later run that changes nothing but the date leaves the file alone.
    path = tmp_path / "topic" / "_provenance.md"
    path.write_text(
        text.replace(
            "Regenerated by `script.py` on ",
            "Regenerated by `script.py` on 2020-01-01 was ",
        )
    )
    stale = path.read_text()
    dl.write_provenance(
        tmp_path / "topic",
        topic="education/demo/topic",
        script="script.py",
        landing_page="https://agency.test/data",
        log=log,
        root=tmp_path,
    )
    assert path.read_text() == stale
    (tmp_path / "empty").mkdir()
    assert not dl.write_provenance(
        tmp_path / "empty",
        topic="t",
        script="s",
        landing_page="p",
        log=log,
        root=tmp_path,
    )


# --- Georgia Insights --------------------------------------------------------


def family(key):
    return next(f for f in gi.FAMILIES if f.key == key)


@pytest.mark.parametrize(
    ("key", "names", "years"),
    [
        (
            "georgia_milestones_end_of_course",
            [
                "2025-2026-EOC-School-Level.xlsx",
                "Full-Year-2024-2025-EOC-State-Level.xlsx",
                "Full_Year_2023-2024_EOC_System_Level.xlsx",
                "Spring_2023_EOC_School_Level.xlsx",
                "Winter 2014 EOC State Level.xls",
            ],
            {2024, 2025, 2026},
        ),
        (
            "georgia_milestones_end_of_grade",
            [
                "Spring-2026-EOG-School-Level-All-Grades.xlsx",
                "Spring_2023_EOG-State_Level-All Grades.xlsx",
            ],
            {2023, 2026},
        ),
        (
            "wida_access",
            [
                "WIDA-ACCESS-2025-State-Results.xlsx",
                "ACCESS_for_ELLs_2019_State_Results.xlsx",
            ],
            {2019, 2025},
        ),
        (
            "enrollment_by_grade_october",
            [
                "FTE Enrollment by Grade Fiscal Year2026-1 School.csv",
                "FTE Enrollment by Grade Fiscal Year2027-3 School.csv",
            ],
            {2026},
        ),
        (
            "ccrpi_climate_star_rating",
            [
                "2025 School Climate Star Ratings.xlsx",
                "2018 CCRPI School Climate Star Rating_10_29_18.xlsx",
            ],
            {2018, 2025},
        ),
    ],
)
def test_gi_held_years_read_every_spelling(tmp_path, key, names, years):
    fam = family(key)
    for name in names:
        held(tmp_path, f"{fam.directory}/{name}")
    assert fam.held_years(tmp_path) == years


def test_gi_urls_are_percent_encoded_file_store_paths():
    assert family("free_reduced_lunch").url(2026, "School") == (
        gi.FILE_STORE + "Student%20Demographics/Free%20Reduced%20Lunch/"
        "Free%20Reduced%20Lunch%20%28FRL%29%20Fiscal%20Year2026%20School.csv"
    )
    assert family("georgia_milestones_end_of_course").file_name(2027, "State") == (
        "2026-2027-EOC-State-Level.xlsx"
    )


def test_gi_families_and_manual_cover_exactly_the_bronze_directories():
    assert set(gi.DIRECTORIES) == tracked_bronze_dirs("georgiainsights")


def test_gi_plan_finds_new_years_and_reissues_and_stops_at_a_gap(tmp_path, log):
    fam = family("wida_access")
    held(tmp_path, "wida_access/WIDA-ACCESS-2025-State-Results.xlsx")
    held_url, next_url = fam.url(2025, ""), fam.url(2026, "")
    client = FakeClient({held_url: (b"x", "Mon"), next_url: (b"y", "Tue")})
    today = dt.date(2026, 11, 10)
    plan = lambda: gi.plan(  # noqa: E731
        client, log, today=today, root=tmp_path, topics={"wida_access"}
    )[0]

    assert [(a.year, a.kind) for a in plan()] == [(2025, dl.CANDIDATE), (2026, dl.NEW)]
    assert client.heads == [held_url, next_url, fam.url(2027, "")]
    assert client.fetched == []  # planning downloads nothing

    log.record(
        "wida_access/WIDA-ACCESS-2025-State-Results.xlsx",
        url=held_url,
        content=b"x",
        last_modified="Mon",
        how="scripted fetch",
    )
    assert plan()[0].kind == dl.UNCHANGED
    client.files[held_url] = (b"x2", "Thu")  # reissued in place
    assert plan()[0].kind == dl.CANDIDATE

    del client.files[next_url]  # 2026 not out: 2027 is not asked about
    client.heads.clear()
    assert [a.year for a in plan()] == [2025]
    assert client.heads == [held_url, next_url]


def test_gi_plan_notes_held_files_the_pattern_cannot_reach(tmp_path, log):
    held(tmp_path, "wida_access/ACCESS_for_ELLs_2023_State_Results.xlsx")
    actions, notes = gi.plan(
        FakeClient({}),
        log,
        today=dt.date(2026, 11, 10),
        root=tmp_path,
        topics={"wida_access"},
    )
    assert actions == []
    assert "pattern does not produce" in notes[0]


def test_gi_explicit_link_must_be_in_the_file_store(tmp_path):
    url = gi.FILE_STORE + "Accountability/CCRPI/2026%20CCRPI%20Progress%2012.01.26.xlsx"
    act = gi.explicit(url, "ccrpi_progress", root=tmp_path)
    assert act.kind == dl.NEW and act.year == 2026
    assert act.key == "ccrpi_progress/2026 CCRPI Progress 12.01.26.xlsx"
    with pytest.raises(ValueError, match="file under"):
        gi.explicit("https://elsewhere.example/file.xlsx", "ccrpi_progress")

"""The school-zone validator's stricter gates (review finding SZ-27), the
structured causes of test D and SABS differences (SZ-20), and the approval
hook that runs the real-gold tests (SZ-25). Synthetic, CI-safe: no gold, no
network.
"""

from __future__ import annotations

import subprocess
import types

import numpy as np
import polars as pl
import pytest
import shapely

from src.etl.education.school_zones.school_attendance_zones import _compare, validate
from src.etl.education.school_zones.school_attendance_zones import _registry as reg

# ── coverage: a short level needs a registry reason ───────────────────────


def _coverage_row(**over) -> dict:
    row = {"district_code": "601", "status": "partial", "reason": "measured"}
    for level in ("elementary", "middle", "high"):
        row[f"level_status_{level}"] = "zoned"
        row[f"pct_land_area_{level}"] = 1.0
        row[f"pct_population_{level}"] = 1.0
    row.update(over)
    return row


def _district(**fields) -> reg.District:
    return reg.District(
        district_code="601",
        name="x",
        tier="A",
        terms={},
        zones=(),
        expected_schools={},
        **fields,
    )


@pytest.fixture
def one_outline(monkeypatch):
    monkeypatch.setattr(validate.ref, "district_outlines", lambda: {"601": {}})


@pytest.mark.parametrize(
    ("row", "short"),
    [
        (_coverage_row(pct_land_area_middle=0.748), True),
        (_coverage_row(pct_population_middle=0.90), True),
        (
            _coverage_row(level_status_high="not_available", pct_land_area_high=None),
            True,
        ),
        # A one-school level's population shortfall is BAF blocks outside
        # the outline: exempt; its land shortfall is not.
        (
            _coverage_row(
                level_status_high="one_school_per_grade", pct_population_high=0.9
            ),
            False,
        ),
        (_coverage_row(), False),
    ],
)
def test_short_level_fails_without_a_registry_reason(one_outline, row, short):
    cov = pl.DataFrame([row])
    res, detail = validate.check_coverage(cov, {"601": _district()})
    assert (res.status == "fail") is short
    assert len(detail) == int(short)
    if short:
        assert "registry gives no reason" in res.details[0]


@pytest.mark.parametrize(
    "district",
    [
        _district(level_notes={"middle": "The district publishes no middle map."}),
        _district(gap_reason="A recent annexation is in no zone."),
        _district(held_new_schools={"New MS": {"level": "middle", "evidence": "e"}}),
    ],
)
def test_short_level_passes_with_a_registry_reason(one_outline, district):
    cov = pl.DataFrame([_coverage_row(pct_land_area_middle=0.748)])
    res, detail = validate.check_coverage(cov, {"601": district})
    assert res.status == "pass"
    assert detail[0]["registry_reason"] in {
        "level_notes",
        "gap_reason",
        "held_new_schools",
    }


def test_held_new_school_at_another_level_is_no_reason(one_outline):
    cov = pl.DataFrame([_coverage_row(pct_land_area_middle=0.748)])
    district = _district(held_new_schools={"New ES": {"level": "elementary"}})
    res, _ = validate.check_coverage(cov, {"601": district})
    assert res.status == "fail"


def test_short_level_must_still_be_marked_partial(one_outline):
    cov = pl.DataFrame([_coverage_row(status="complete", pct_land_area_middle=0.9)])
    district = _district(level_notes={"middle": "why"})
    res, _ = validate.check_coverage(cov, {"601": district})
    assert res.status == "fail" and "status complete" in res.details[0]


# ── overlaps: across levels at a shared grade, and a cumulative cap ───────


@pytest.fixture
def blocks(monkeypatch):
    """A 1 x 0.01 degree district of 100 narrow blocks of 50 residents."""
    district = shapely.box(-84.0, 33.0, -83.0, 33.01)
    cells = [
        shapely.box(-84.0 + i / 100, 33.0, -84.0 + (i + 1) / 100, 33.01)
        for i in range(100)
    ]
    monkeypatch.setattr(validate.ref, "container", lambda *a, **k: district)
    monkeypatch.setattr(
        validate.ref,
        "blocks",
        lambda: (
            pl.DataFrame({"population": [50] * 100}),
            np.array(cells, dtype=object),
        ),
    )
    monkeypatch.setattr(validate, "_BLOCKS_EA", None)
    return cells


def _zones(rows):
    df = pl.DataFrame(
        [r[:5] for r in rows],
        schema=[
            "district_code",
            "school_code",
            "zone_level",
            "grade_low",
            "grade_high",
        ],
        orient="row",
    )
    return df, np.array([r[5] for r in rows], dtype=object)


def _overlaps(rows, exceptions=()):
    df, geoms = _zones(rows)
    return validate.check_overlaps(
        df, geoms, {"601": _district(overlap_exceptions=tuple(exceptions))}
    )


def test_rows_of_different_levels_are_compared_at_a_shared_grade(blocks):
    """A K-8 school's middle row (06-08) against a K-6 school's elementary
    row: they share grade 6, so a populated overlap fails."""
    k6 = shapely.box(-84.0, 33.0, -83.5, 33.01)
    k8_middle = shapely.box(-83.53, 33.0, -83.0, 33.01)  # 3 blocks overlap
    res, detail = _overlaps(
        [
            ("601", "0001", "elementary", "k", "06", k6),
            ("601", "0002", "middle", "06", "08", k8_middle),
        ]
    )
    assert res.status == "fail"
    (pair,) = detail["pairs"]
    assert pair["shared_grades"] == "06-06"
    assert pair["residents_2020"] == pytest.approx(150, rel=0.01)
    # Documented at either row's level, it passes.
    doc = [{"level": "middle", "schools": ["0001", "0002"], "reason": "r"}]
    res, detail = _overlaps(
        [
            ("601", "0001", "elementary", "k", "06", k6),
            ("601", "0002", "middle", "06", "08", k8_middle),
        ],
        doc,
    )
    assert res.status == "pass" and detail["pairs"][0]["documented"]


def test_rows_of_different_levels_without_a_shared_grade_never_conflict(blocks):
    whole = shapely.box(-84.0, 33.0, -83.0, 33.01)
    res, detail = _overlaps(
        [
            ("601", "0001", "elementary", "k", "05", whole),
            ("601", "0002", "middle", "06", "08", whole),
        ]
    )
    assert res.status == "pass" and detail["pairs"] == []


def _slivers(n_pairs: int) -> list[tuple]:
    """``n_pairs`` pairs of zones, each overlapping by 4 residents (0.08% of
    the district's area): under every per-pair limit."""
    rows = []
    for i in range(n_pairs):
        x = -84.0 + i / 100
        rows.append(
            (
                "601",
                f"{2 * i:04d}",
                "elementary",
                "k",
                "05",
                shapely.box(x, 33.0, x + 0.006, 33.01),
            )
        )
        rows.append(
            (
                "601",
                f"{2 * i + 1:04d}",
                "elementary",
                "k",
                "05",
                shapely.box(x + 0.0052, 33.0, x + 0.0095, 33.01),
            )
        )
    return rows


def test_many_small_overlaps_fail_the_cumulative_cap(blocks):
    res, detail = _overlaps(_slivers(20))  # 20 pairs x 4 residents = 80
    assert res.status == "pass"
    res, detail = _overlaps(_slivers(30))  # 120 residents
    assert res.status == "fail"
    assert "cap 100" in res.details[0]
    (level,) = detail["undocumented_by_level"]
    assert level["pairs"] == 30
    assert level["residents_2020"] == pytest.approx(120, rel=0.01)


def test_documented_sliver_total_raises_only_its_own_level_cap(blocks):
    star = [
        {"level": "elementary", "schools": "*", "max_residents": 150, "reason": "r"}
    ]
    res, _ = _overlaps(_slivers(30), star)
    assert res.status == "pass"
    res, _ = _overlaps(_slivers(40), star)  # 160 > 150
    assert res.status == "fail"
    other = [{"level": "middle", "schools": "*", "max_residents": 500, "reason": "r"}]
    res, _ = _overlaps(_slivers(30), other)
    assert res.status == "fail"


def test_overlap_exception_entries_are_checked(tmp_path):
    def load(entry):
        p = tmp_path / "sources.yaml"
        p.write_text(
            reg.dump_yaml(
                {
                    "districts": {
                        "601": {
                            "tier": "B",
                            "pending": "p",
                            "overlap_exceptions": [entry],
                        }
                    }
                }
            )
        )
        return reg.load_sources(p)

    assert load({"level": "elementary", "schools": ["0001", "0002"], "reason": "r"})
    with pytest.raises(reg.RegistryError, match="max_residents"):
        load({"level": "elementary", "schools": "*", "reason": "r"})
    with pytest.raises(reg.RegistryError, match="a reason is required"):
        load({"level": "elementary", "schools": ["0001", "0002"]})
    with pytest.raises(reg.RegistryError, match="two school codes"):
        load({"level": "elementary", "schools": ["0001"], "reason": "r"})


# ── test A: exceptions keyed with the grade band ──────────────────────────


@pytest.fixture
def school_at_origin(monkeypatch):
    school = types.SimpleNamespace(latitude=33.005, longitude=-83.995)
    monkeypatch.setattr(validate, "school_lookup", lambda: {("601", "0001"): school})
    monkeypatch.setattr(validate.reg, "load_sources", lambda: {})


def _test_a(rows, exceptions):
    df, geoms = _zones(rows)
    res, stats = validate.test_a_schools(df, geoms, exceptions, "t")
    return res, stats


HOME = shapely.box(-84.0, 33.0, -83.99, 33.01)
AWAY = shapely.box(-83.5, 33.0, -83.49, 33.01)


def test_a_band_key_excuses_only_its_band(school_at_origin):
    rows = [
        ("601", "0001", "middle", "06", "08", HOME),
        ("601", "0001", "middle", "07", "08", AWAY),
    ]
    res, stats = _test_a(rows, {"601|0001|middle|07-08": {"evidence": "e"}})
    assert res.status == "pass" and len(stats["documented_exceptions"]) == 1
    # A key without the band is ambiguous for a school with two rows.
    res, _ = _test_a(rows, {"601|0001|middle": {"evidence": "e"}})
    assert res.status == "fail" and "601|0001|middle|07-08" in res.details[0]


def test_a_level_key_still_works_for_a_single_row(school_at_origin):
    rows = [("601", "0001", "middle", "06", "08", AWAY)]
    res, _ = _test_a(rows, {"601|0001|middle": {"evidence": "e"}})
    assert res.status == "pass"


# ── structured causes ─────────────────────────────────────────────────────


def test_causes_need_a_kind_and_explicit_schools():
    ok = reg.parse_causes(
        "w",
        [
            {"kind": "rezoned", "schools": ["0101"], "cause": "c"},
            {"kind": "copy_outdated", "schools": "*", "level": "middle", "cause": "c"},
        ],
    )
    assert ok[0]["schools"] == ("0101",) and ok[1]["schools"] == "*"
    for bad, msg in (
        ({"schools": ["0101"], "cause": "c"}, "kind"),
        ({"kind": "moved", "schools": ["0101"], "cause": "c"}, "kind"),
        ({"kind": "rezoned", "cause": "c"}, "schools must be"),
        ({"kind": "rezoned", "schools": ["*"], "cause": "c"}, "schools must be"),
        ({"kind": "rezoned", "schools": ["0101"]}, "cause text"),
        ({"kind": "rezoned", "schools": "*", "level": "junior", "cause": "c"}, "level"),
    ):
        with pytest.raises(reg.RegistryError, match=msg):
            reg.parse_causes("w", [bad])


def test_a_cause_naming_the_school_wins_over_a_wildcard():
    causes = reg.parse_causes(
        "w",
        [
            {"kind": "copy_outdated", "schools": "*", "cause": "wild"},
            {
                "kind": "unexplained",
                "schools": ["0101"],
                "level": "middle",
                "cause": "own",
            },
        ],
    )
    assert reg.match_cause(causes, "0101", "middle")["cause"] == "own"
    assert reg.match_cause(causes, "0101", "high")["cause"] == "wild"
    assert reg.match_cause(causes, "0202", "middle")["cause"] == "wild"
    assert reg.match_cause((), "0101", "middle") is None


def _sabs_row(school: str, agreement: float) -> dict:
    return {
        "district_code": "601",
        "school_code": school,
        "zone_level": "elementary",
        "grade_low": "k",
        "method": "official_gis",
        "area_iou": agreement,
        "population_agreement": agreement,
        "population": 1000,
        "identical": False,
    }


def test_sabs_report_counts_unexplained_causes_separately(monkeypatch):
    rows = [
        _sabs_row("0101", 0.30),  # a named rezoning
        _sabs_row("0102", 0.30),  # recorded as unexplained
        _sabs_row("0103", 0.30),  # only the wildcard
        _sabs_row("0104", 0.30),  # no cause at all (wildcard limited to middle)
        _sabs_row("0105", 0.99),  # agrees: not flagged
    ]
    rows[3]["zone_level"] = "high"
    monkeypatch.setattr(
        _compare, "compare_sabs", lambda df, g, m: (rows, {"zones_compared": 5})
    )
    district = _district(
        sabs_causes=reg.parse_causes(
            "w",
            [
                {"kind": "rezoned", "schools": ["0101"], "cause": "board 2020"},
                {"kind": "unexplained", "schools": ["0102"], "cause": "no record"},
                {
                    "kind": "realigned",
                    "schools": "*",
                    "level": "elementary",
                    "cause": "all",
                },
            ],
        )
    )
    res, detail = validate.report_sabs(None, None, None, {"601": district})
    s = detail["summary"]["causes"]
    assert s["flagged"] == 4
    assert s["explained_by_named_cause"] == 1
    assert s["explained_by_wildcard_cause"] == ["601/0103 elementary"]
    assert s["recorded_unexplained"] == 1
    assert s["no_cause"] == 1
    assert res.status == "warning"
    assert any("0102" in d and "unexplained" in d for d in res.details)
    assert any("0104" in d and "needs a known rezoning" in d for d in res.details)
    assert not any("0101" in d or "0103" in d for d in res.details)


def test_registry_rejects_a_sabs_cause_without_schools(tmp_path):
    p = tmp_path / "sources.yaml"
    p.write_text(
        reg.dump_yaml(
            {
                "districts": {
                    "601": {
                        "tier": "B",
                        "pending": "p",
                        "sabs_causes": [{"kind": "rezoned", "cause": "c"}],
                    }
                }
            }
        )
    )
    with pytest.raises(reg.RegistryError, match="sabs_causes"):
        reg.load_sources(p)


def test_every_registry_cause_has_a_kind_and_explicit_schools():
    """The tracked registry itself parses (every cause structured)."""
    districts = reg.load_sources()
    causes = [c for d in districts.values() for c in d.sabs_causes] + [
        c
        for d in districts.values()
        for copy in d.copies
        for c in copy.params.get("causes") or ()
    ]
    assert causes and all(c["kind"] in reg.CAUSE_KINDS for c in causes)


# ── approval runs the real-gold tests ─────────────────────────────────────


def _approve_module():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parent.parent / "scripts" / "approve_topic.py"
    spec = importlib.util.spec_from_file_location("approve_topic_under_test", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize(
    ("code", "tail", "ok"),
    [
        (0, "40 passed, 3 xfailed in 50.0s", True),
        (1, "1 failed, 39 passed in 50.0s", False),
        (0, "40 skipped in 1.0s", False),
    ],
)
def test_approval_runs_the_school_zone_real_gold_tests(monkeypatch, code, tail, ok):
    mod = _approve_module()
    calls = []

    def fake_run(cmd, **kw):
        calls.append(cmd)
        return subprocess.CompletedProcess(
            cmd, code, stdout=f"....\n{tail}\n", stderr=""
        )

    monkeypatch.setattr(mod.subprocess, "run", fake_run)
    got, detail = mod.real_gold_tests_state(
        "education/school_zones/school_attendance_zones"
    )
    assert got is ok
    assert "--run-data" in calls[0]
    assert "tests/test_school_zones_review_real_gold.py" in calls[0]
    # Other topics run nothing.
    calls.clear()
    assert mod.real_gold_tests_state("education/gosa/act_scores")[0] is True
    assert calls == []

"""Pure-function tests for the medicare_clinicians transform.

No bronze and no gold (CI has neither): the specialty pins, the placement
rule, the distinct-clinician cube, snapshot discovery and selection, the
read-loss count and the limitations cut, on small in-memory inputs.
"""

from __future__ import annotations

from pathlib import Path

import polars as pl
import pytest

from src.etl.health.cms.medicare_clinicians import transform as t
from src.utils.transformers import TransformManifest


def _manifest(tmp_path: Path) -> TransformManifest:
    return TransformManifest(topic=t.TOPIC, bronze_dir=tmp_path, gold_dir=tmp_path)


# --- specialty groups --------------------------------------------------------


def test_specialty_pins_cover_89_values_once():
    assert len(t.SPECIALTY_MAP) == t.NUM_PINNED_SPECIALTIES == 89
    grouped = [s for specs in t.GROUP_SPECIALTIES.values() for s in specs]
    assert len(grouped) == len(set(grouped)) == 16
    assert not set(grouped) & set(t.ALL_ONLY_SPECIALTIES)
    assert t.GROUP_VALUES == [
        "all",
        "primary_care",
        "ob_gyn",
        "behavioral_health",
        "np_pa",
    ]


@pytest.mark.parametrize(
    ("spec", "group"),
    [
        ("FAMILY PRACTICE", "primary_care"),
        ("PEDIATRIC MEDICINE", "primary_care"),
        ("OBSTETRICS/GYNECOLOGY", "ob_gyn"),
        ("CLINICAL SOCIAL WORKER", "behavioral_health"),
        ("ADDICTION MEDICINE", "behavioral_health"),
        ("NURSE PRACTITIONER", "np_pa"),
        ("PHYSICIAN ASSISTANT", "np_pa"),
        ("HOSPITALIST", "all"),
        ("CERTIFIED NURSE MIDWIFE (CNM)", "all"),
        ("GYNECOLOGICAL ONCOLOGY", "all"),
        ("PREVENTIVE MEDICINE", "all"),
    ],
)
def test_specialty_map(spec, group):
    assert t.SPECIALTY_MAP[spec] == group


def test_unknown_specialty_stops(tmp_path):
    rows = pl.DataFrame({t.SPEC_SRC: ["FAMILY PRACTICE", "SPACE MEDICINE"]})
    with pytest.raises(ValueError, match="SPACE MEDICINE"):
        t.map_specialty(rows, 2026, _manifest(tmp_path))


def test_map_specialty_sets_group_and_records(tmp_path):
    manifest = _manifest(tmp_path)
    rows = pl.DataFrame({t.SPEC_SRC: ["FAMILY PRACTICE", "HOSPITALIST"]})
    out = t.map_specialty(rows, 2026, manifest)
    assert out["group"].to_list() == ["primary_care", None]
    assert manifest.categorical_mappings["specialty_group"].unmapped_count == 0


# --- placement ---------------------------------------------------------------

ROWS = pl.DataFrame(
    {
        "address_id": ["a1", "a2", "a3", "a4", "a5", None, "a6", "a7"],
        "zip5": [
            "30303",
            "30303",
            "35603",
            "30030",
            "30030",
            "30030",
            "30374",
            "71446",
        ],
        t.NPI_SRC: ["1", "2", "3", "4", "5", "6", "7", "8"],
        t.SPEC_SRC: ["FAMILY PRACTICE"] * 8,
    }
)
GEO = pl.DataFrame(
    {
        "address_id": ["a1", "a2", "a3", "a4", "a5", "a6", "a7"],
        "match": ["Match", "Match", "Match", "No_Match", "Tie", "No_Match", "No_Match"],
        "match_type": ["Exact", "Non_Exact", "Non_Exact", None, None, None, None],
        "geo_state_fips": ["13", "13", "01", None, None, None, None],
        "geo_county": ["13121", "13089", "01103", None, None, None, None],
    }
)
LARGEST = pl.DataFrame({"zcta": ["30303", "30030"], "county_fips": ["13121", "13089"]})
COUNTIES = {"13121", "13089"}


def test_place_rows_methods_and_counties():
    placed = t.place_rows(ROWS, GEO, LARGEST, COUNTIES)
    got = dict(zip(placed[t.NPI_SRC], zip(placed["method"], placed["county_fips"])))
    assert got == {
        "1": (t.GEOCODED_EXACT, "13121"),
        "2": (t.GEOCODED_NON_EXACT, "13089"),  # geocode beats the ZIP rule
        "3": (t.MATCHED_OUTSIDE_GEORGIA, None),  # never sent to the ZIP rule
        "4": (t.ZIP_RULE_NO_MATCH, "13089"),
        "5": (t.ZIP_RULE_TIE, "13089"),
        "6": (t.ZIP_RULE_NO_STREET, "13089"),
        "7": (t.GEORGIA_UNPLACED, None),  # Georgia ZIP, not a ZCTA
        "8": (t.NOT_GEORGIA_ZIP, None),
    }
    in_ga = dict(zip(placed[t.NPI_SRC], placed["in_georgia"]))
    assert [n for n, v in in_ga.items() if not v] == ["3", "8"]


def test_place_rows_stops_on_a_street_without_geocode():
    with pytest.raises(ValueError, match="no geocode"):
        t.place_rows(ROWS, GEO.filter(pl.col("address_id") != "a4"), LARGEST, COUNTIES)


def test_place_rows_stops_on_a_county_outside_the_dimension():
    with pytest.raises(ValueError, match="not in the counties dimension"):
        t.place_rows(ROWS, GEO, LARGEST, {"13121"})


# --- the cube ----------------------------------------------------------------


def _placed(rows: list[tuple]) -> pl.DataFrame:
    return pl.DataFrame(
        rows,
        schema={
            "year": pl.Int32,
            t.NPI_SRC: pl.Utf8,
            "county_fips": pl.Utf8,
            "group": pl.Utf8,
            "in_georgia": pl.Boolean,
        },
        orient="row",
    )


def test_cube_counts_distinct_clinicians_per_place():
    placed = _placed(
        [
            # one NP at two addresses in county A and one in county B
            (2026, "1", "13001", "np_pa", True),
            (2026, "1", "13001", "np_pa", True),
            (2026, "1", "13003", "np_pa", True),
            # a hospitalist in A (all only)
            (2026, "2", "13001", None, True),
            # a clinician in Georgia's row only (lockbox ZIP)
            (2026, "3", None, "primary_care", True),
            # excluded: matched in another state
            (2026, "4", None, "primary_care", False),
        ]
    )
    cube = t.build_cube(placed, [2026], ["13001", "13003", "13005"])
    assert cube.height == 4 * len(t.GROUP_VALUES)
    n = {
        (r["county_fips"], r["specialty_group"]): r[t.KEY_METRIC]
        for r in cube.iter_rows(named=True)
    }
    assert n[(None, "all")] == 3  # 1, 2 and 3 once each; 4 excluded
    assert n[(None, "np_pa")] == 1
    assert n[(None, "primary_care")] == 1
    assert n[("13001", "all")] == 2
    assert n[("13003", "all")] == 1  # county rows sum to 3, not Georgia's 3
    assert n[("13001", "np_pa")] == 1
    assert n[("13005", "all")] == 0  # zero-filled
    assert cube["tract_geoid"].null_count() == cube.height


def test_build_gold_shape_and_state_nulls():
    placed = _placed([(2026, "1", "13001", "ob_gyn", True)])
    gold = t.build_gold(placed, [2026], ["13001", "13003"])
    assert gold.columns == t.STANDARD_COLUMNS
    state = gold.filter(pl.col("detail_level") == "state")
    assert state.height == len(t.GROUP_VALUES)
    assert state["county_fips"].null_count() == state.height


# --- snapshots and reading ---------------------------------------------------


def _touch(d: Path, *names: str) -> None:
    for name in names:
        (d / name).write_text("x")


def test_discover_and_select_snapshots(tmp_path, monkeypatch):
    monkeypatch.setattr(t, "BRONZE_DIR", tmp_path)
    stem = t.CLINICIANS_STEM
    _touch(
        tmp_path,
        f"{stem}_2026-10-24.csv",
        f"{stem}_metadata_2026-10-24.json",
        f"{stem}_2026-11-20.csv",
        f"{stem}_metadata_2026-11-20.json",
        "census_geocoder_2026-11-20_batch01_request.csv",
        "census_geocoder_2026-11-20_batch01_response.csv",
        "bronze-data-structure.md",
    )
    snaps = t.discover_snapshots()
    assert [s.date for s in snaps] == ["2026-10-24", "2026-11-20"]
    manifest = _manifest(tmp_path)
    chosen = t.select_snapshots(snaps, manifest)
    assert {y: s.date for y, s in chosen.items()} == {2026: "2026-11-20"}
    assert manifest.notes["snapshot_selection"]["snapshots_superseded"] == {
        f"{stem}_2026-10-24.csv": f"{stem}_2026-11-20.csv"
    }


def test_discover_snapshots_stops_on_unknown_or_orphan_files(tmp_path, monkeypatch):
    monkeypatch.setattr(t, "BRONZE_DIR", tmp_path)
    stem = t.CLINICIANS_STEM
    _touch(tmp_path, f"{stem}_2026-10-24.csv", f"{stem}_metadata_2026-10-24.json")
    _touch(tmp_path, "notes.txt")
    with pytest.raises(FileNotFoundError, match="unexpected"):
        t.discover_snapshots()
    (tmp_path / "notes.txt").unlink()
    _touch(tmp_path, "census_geocoder_2026-09-01_batch01_response.csv")
    with pytest.raises(FileNotFoundError, match="no snapshot"):
        t.discover_snapshots()


def test_count_national_rows_matches_lines(tmp_path):
    path = tmp_path / "x.csv"
    path.write_text("State,b\nGA,2\nAL,4\n")
    snap = t.Snapshot("2026-10-24", path, tmp_path / "m.json")
    manifest = _manifest(tmp_path)
    national, by_state = t.count_national_rows(snap, manifest)
    assert national == 2
    assert by_state.columns == ["State", "rows"]
    assert manifest.read_loss_events == []


def test_count_national_rows_stops_on_a_multiline_field(tmp_path):
    path = tmp_path / "x.csv"
    path.write_text('State,b\nGA,"two\nlines"\nAL,4\n')
    snap = t.Snapshot("2026-10-24", path, tmp_path / "m.json")
    with pytest.raises(ValueError, match="data lines"):
        t.count_national_rows(snap, _manifest(tmp_path))


# --- contract prose ----------------------------------------------------------


def _facts() -> dict:
    method = {"rows": 0, "clinicians": 0, "addresses": 0}
    by_method = {m: dict(method) for m in t.PLACEMENT_METHODS}
    by_method[t.GEOCODED_EXACT]["rows"] = 62_196
    by_method[t.GEOCODED_NON_EXACT]["rows"] = 25_198
    by_method[t.ZIP_RULE_NO_MATCH]["rows"] = 11_748
    by_method[t.GEORGIA_UNPLACED]["rows"] = 1_392
    return {
        2026: {
            "snapshot": "2026-10-24",
            "modified": "2026-10-02",
            "released": "2026-10-15",
            "by_method": by_method,
            "georgia_rows": 100_534,
            "georgia_clinicians": 48_845,
            "county_sum_all": 69_915,
            "clinicians_in_two_or_more_counties": 15_092,
            "clinicians_only_in_georgia_row": 1_139,
        }
    }


def test_limitations_lead_caveats_survive_data_talks_cut():
    text = t.limitations_text(_facts())
    t.check_limitations_cut(text)  # raises if a lead caveat is cut
    assert "2026-10-24" in text
    assert "Georgia minus the sum of counties means nothing" in text


def test_year_meaning_names_the_snapshot_and_release():
    text = t.year_meaning_text(_facts())
    assert "2026: pulled 2026-10-24" in text
    assert "modified 2026-10-02" in text

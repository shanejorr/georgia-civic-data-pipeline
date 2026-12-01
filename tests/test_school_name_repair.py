"""Truncated school- and district-name repair in the education dimension build.

Pure tests over synthetic frames (no bronze, no gold): the rule that restores
a name the source cut at a fixed width from a longer spelling of the same
school (or charter district), and the per-source row helpers
``build_schools`` / ``build_districts`` share with it.
"""

import re

import polars as pl
import pytest

from src.etl.education import build_dimensions
from src.etl.education.build_dimensions import (
    DISTRICT_NAME_RENAMES,
    HARDCODED_DISTRICTS,
    SCHOOL_NAME_OVERRIDES,
    _adds_only_suffix,
    _apply_district_renames,
    _strip_charter_container_prefixes,
    _truncation_cut,
    build_schools,
    district_name_observations,
    repair_truncated_district_names,
    repair_truncated_school_names,
    school_name_observations,
)

D = "999"  # a district code no registry list uses


def _schools(*rows: tuple[str, str]) -> pl.DataFrame:
    """A schools frame: (school_code, school_name) rows in district D."""
    return pl.DataFrame(
        {
            "district_code": [D] * len(rows),
            "school_code": [c for c, _ in rows],
            "school_name": [n for _, n in rows],
        }
    )


def _obs(*rows: tuple[str, str, int]) -> pl.DataFrame:
    """Observed spellings: (school_code, school_name, year) rows in D."""
    return pl.DataFrame(
        {
            "district_code": [D] * len(rows),
            "school_code": [c for c, _, _ in rows],
            "school_name": [n for _, n, _ in rows],
            "year": [y for _, _, y in rows],
        },
        schema_overrides={"year": pl.Int32},
    )


def _ccd(*rows: tuple[str, str]) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "district_code": [D] * len(rows),
            "school_code": [c for c, _ in rows],
            "ccd_school_name": [n for _, n in rows],
        }
    )


def _repair(schools, obs, ccd=None):
    out, audit = repair_truncated_school_names(schools, obs, ccd)
    names = dict(out.select("school_code", "school_name").iter_rows())
    return out, audit, names


def _status(audit: pl.DataFrame, code: str) -> str | None:
    row = audit.filter(pl.col("school_code") == code)
    return row["status"].item() if row.height else None


# A filler school whose spellings put common words in the vocabulary.
FILLER = ("0900", "Filler High Elementary School Center Academy Program")


class TestTruncationCut:
    def test_mid_word(self):
        assert (
            _truncation_cut(
                "Lakeview-Fort Oglethorpe High Schoo",
                "LAKEVIEW-FORT OGLETHORPE HIGH SCHOOL",
            )
            == "mid_word"
        )

    def test_width_cut_on_a_word_boundary(self):
        name = "Aaron Cohn Regional Youth Detention"
        assert len(name) == 35
        assert _truncation_cut(name, name + " Center") == "width"

    def test_width_cut_on_a_space_is_one_shorter(self):
        name = "Floyd L. Shelton Elementary School"
        assert len(name) == 34
        assert _truncation_cut(name, name + " at Crossroad") == "width"

    def test_word_boundary_off_width_is_not_a_cut(self):
        assert _truncation_cut("Dutchtown High", "DUTCHTOWN HIGH SCHOOL") is None

    def test_short_name_width_needs_the_same_year(self):
        assert _truncation_cut("Intown Charter", "Intown Charter Academy") is None
        assert (
            _truncation_cut("Intown Charter", "Intown Charter Academy", same_year=True)
            == "width"
        )

    def test_flag_suffix_is_not_an_extension(self):
        name = "Annie Belle Clark Elementary School"
        assert _truncation_cut(name, name.upper() + " *") is None

    def test_not_a_prefix(self):
        assert _truncation_cut("World Lang Aca", "World Language Academy") is None

    def test_whitespace_normalized(self):
        assert _truncation_cut("Rice  Elem", "Rice Elementary School") == "mid_word"

    @pytest.mark.parametrize(
        ("name", "longer"),
        [
            (
                "SOUTHWEST GEORGIA STEM CHARTER ACAD",
                "Southwest Georgia S.T.E.M. Charter Academy",
            ),
            (
                "Barack H Obama Elementary Magnet Sc",
                "Barack H. Obama Elementary Magnet School of Technology",
            ),
            (
                "Bazoline E Usher Collier Heights El",
                "Bazoline E. Usher/Collier Heights Elementary School",
            ),
            (
                "GWINNETT SCHOOL OF MATHEMATICS SCIE",
                "Gwinnett School of Mathematics, Science and Technology",
            ),
            (
                "Coretta Scott King Young Womens Lea",
                "Coretta Scott King Young Women's Leadership Academy",
            ),
            # "@" reads as "at", "&" as "and".
            (
                "VIRTUAL PREPARATORY ACADEMY OF GA A",
                "Virtual Preparatory Academy of GA @ Jenkins",
            ),
            (
                "HARRIET TUBMAN SCHOOL OF SCIENCE AN",
                "Harriet Tubman School of Science & Technology",
            ),
        ],
    )
    def test_mid_word_with_punctuation_ignored(self, name, longer):
        assert _truncation_cut(name, longer) == "mid_word_ignoring_punctuation"

    def test_width_with_punctuation_ignored(self):
        name = "Georgia Baptist Childrens Home And"
        assert len(name) == 34  # a 35-character cut on a space
        longer = "Georgia Baptist Children's Home and Family Ministries"
        assert _truncation_cut(name, longer) == "width_ignoring_punctuation"
        # Off a field width, a word-boundary cut is no cut.
        assert _truncation_cut("Georgia Baptist Childrens", longer) is None

    def test_punctuation_never_joins_words(self):
        # The longer spelling may add breaks, never remove one.
        assert _truncation_cut("Lake Side El", "Lakeside Elementary School") is None
        assert _truncation_cut("Lakeside El", "Lake-Side Elementary") == (
            "mid_word_ignoring_punctuation"
        )

    def test_punctuation_ignored_still_needs_an_extension(self):
        assert _truncation_cut("Mt Zion Middle", "Mt. Zion Middle") is None
        assert _truncation_cut("World Lang Aca", "World Language Academy") is None


class TestRepair:
    def test_mid_word_cut_repaired_and_title_cased(self):
        _, audit, names = _repair(
            _schools(("0101", "East Dekalb Special Education Cente")),
            _obs(
                ("0101", "EAST DEKALB SPECIAL EDUCATION CENTE", 2025),
                ("0101", "East DeKalb Special Education Center", 2024),
            ),
        )
        assert names["0101"] == "East DeKalb Special Education Center"
        row = audit.row(0, named=True)
        assert row["status"] == "repaired"
        assert row["evidence"] == "mid_word"
        assert row["repaired_from"] == "gosa"
        assert row["school_name"] == "East Dekalb Special Education Cente"

    def test_suffix_and_apostrophe_casing(self):
        _, _, names = _repair(
            _schools(("0101", "Edward L. Bouie, Sr. Elementary Sch")),
            _obs(("0101", "Edward L. Bouie, Sr. Elementary School", 2024)),
        )
        assert names["0101"] == "Edward L. Bouie, Sr. Elementary School"

    def test_width_cut_repaired(self):
        _, audit, names = _repair(
            _schools(("0101", "Aaron Cohn Regional Youth Detention")),
            _obs(("0101", "Aaron Cohn Regional Youth Detention Center", 2024)),
        )
        assert names["0101"] == "Aaron Cohn Regional Youth Detention Center"
        assert audit["evidence"].item() == "width"

    def test_shorter_real_name_left_as_is(self):
        out, audit, names = _repair(
            _schools(("0101", "Dutchtown High"), FILLER),
            _obs(
                ("0101", "Dutchtown High", 2025),
                ("0101", "DUTCHTOWN HIGH SCHOOL", 2009),
                (FILLER[0], FILLER[1], 2024),
            ),
        )
        assert names["0101"] == "Dutchtown High"
        assert audit.height == 0

    def test_short_name_cut_needs_full_spelling_in_its_year(self):
        _, _, names = _repair(
            _schools(("0101", "Intown Charter"), ("0102", "Saxon Hollow")),
            _obs(
                ("0101", "INTOWN CHARTER", 2015),
                ("0101", "Intown Charter Academy", 2015),
                ("0102", "Saxon Hollow", 2016),
                ("0102", "Saxon Hollow Elementary School", 2012),
            ),
        )
        assert names["0101"] == "Intown Charter Academy"
        assert names["0102"] == "Saxon Hollow"

    def test_gosa_preferred_over_nces(self):
        cut = "Perry Career Academy - Eula Wilburn"
        _, audit, names = _repair(
            _schools(("0101", cut)),
            _obs(("0101", cut + " Ponds Perry Center for Learning", 2024)),
            _ccd(("0101", cut + " Ponds Center")),
        )
        assert names["0101"] == cut + " Ponds Perry Center For Learning"
        assert audit["repaired_from"].item() == "gosa"

    def test_nces_used_when_bronze_has_no_full_form(self):
        _, audit, names = _repair(
            _schools(("0101", "Muscogee Education Transition Cente")),
            _obs(("0101", "MUSCOGEE EDUCATION TRANSITION CENTE", 2025)),
            _ccd(("0101", "Muscogee Education Transition Center")),
        )
        assert names["0101"] == "Muscogee Education Transition Center"
        assert audit["repaired_from"].item() == "nces"

    def test_latest_year_wins_then_shortest(self):
        _, _, names = _repair(
            _schools(
                ("0101", "Wesley International Academy Charte"),
                ("0102", "Coretta Scott K"),
            ),
            _obs(
                ("0101", "Wesley International Academy Charter Facility", 2022),
                ("0101", "Wesley International Academy Charter", 2024),
                ("0102", "Coretta Scott King Academy Middle School", 2015),
                ("0102", "Coretta Scott King Academy Middle School - C", 2015),
            ),
        )
        assert names["0101"] == "Wesley International Academy Charter"
        assert names["0102"] == "Coretta Scott King Academy Middle School"

    def test_candidate_cut_by_a_longer_one_loses(self):
        _, _, names = _repair(
            _schools(("0101", "Gwinnett Inter")),
            _obs(
                ("0101", "GWINNETT INTERVENTION EDUCATION (GI", 2025),
                ("0101", "Gwinnett InterVention Education (GIVE) Center East", 2024),
            ),
        )
        assert names["0101"] == "Gwinnett Intervention Education (Give) Center East"

    def test_no_full_form_left_alone_and_listed(self):
        cut75 = (
            "Arabia Mountain High School - Academy of Engineering, Medicine and "
            "Environm"
        )
        assert len(cut75) == 75
        _, audit, names = _repair(
            _schools(("0101", "Arabia Mountain High School - Acade"), FILLER),
            _obs(
                ("0101", cut75, 2025),
                ("0101", cut75.replace(",", ""), 2010),
                *[(FILLER[0], FILLER[1], 2024)],
            ),
            # NCES's own 59-character cut.
            _ccd(("0101", cut75[:52].replace(",", "-") + "- Medic")),
        )
        assert names["0101"] == "Arabia Mountain High School - Acade"
        row = audit.filter(pl.col("school_code") == "0101").row(0, named=True)
        assert row["status"] == "left_alone"
        assert row["repaired_name"] is None
        assert "Environm" in row["note"]

    def test_fragment_at_width_without_candidates_listed(self):
        _, audit, names = _repair(
            _schools(("0101", "Harriet Tubman School Of Science An"), FILLER),
            _obs((FILLER[0], FILLER[1], 2024)),
        )
        assert names["0101"] == "Harriet Tubman School Of Science An"
        assert _status(audit, "0101") == "left_alone"
        assert _status(audit, FILLER[0]) is None

    def test_cut_without_the_full_forms_punctuation_repaired(self):
        # GOSA's capitals spellings drop punctuation: "Childrens" of
        # "Children's", "Stem" of "S.T.E.M.".
        _, audit, names = _repair(
            _schools(
                ("0101", "Georgia Baptist Childrens Home And"),
                ("0102", "Southwest Georgia Stem Charter Acad"),
            ),
            _obs(
                ("0101", "GEORGIA BAPTIST CHILDRENS HOME AND", 2025),
                ("0101", "Georgia Baptist Children's Home and Family Ministries", 2025),
                ("0102", "SOUTHWEST GEORGIA STEM CHARTER ACAD", 2026),
                ("0102", "Southwest Georgia S.T.E.M. Charter Academy", 2026),
            ),
        )
        assert names == {
            "0101": "Georgia Baptist Children's Home And Family Ministries",
            "0102": "Southwest Georgia S.T.E.M. Charter Academy",
        }
        rows = audit.sort("school_code").to_dicts()
        assert [r["status"] for r in rows] == ["repaired", "repaired"]
        assert [r["evidence"] for r in rows] == [
            "width_ignoring_punctuation",
            "mid_word_ignoring_punctuation",
        ]

    def test_full_form_found_with_punctuation_ignored_in_nces(self):
        _, audit, names = _repair(
            _schools(("0101", "Webster County Elementary Middle Sc")),
            _obs(("0101", "WEBSTER COUNTY ELEMENTARY MIDDLE SC", 2025)),
            _ccd(("0101", "Webster County Elementary/Middle School")),
        )
        assert names["0101"] == "Webster County Elementary/Middle School"
        assert audit["repaired_from"].item() == "nces"

    def test_short_abbreviation_listed(self):
        _, audit, names = _repair(
            _schools(("0101", "World Lang Aca"), FILLER),
            _obs(("0101", "WORLD LANG ACA", 2015), (FILLER[0], FILLER[1], 2024)),
            _ccd(("0102", "World Language Academy")),
        )
        assert names["0101"] == "World Lang Aca"
        assert _status(audit, "0101") == "left_alone"

    def test_complete_width_name_not_listed(self):
        name = "Andrea B Williams Elementary School"
        assert len(name) == 35
        _, audit, _ = _repair(
            _schools(("0101", name), FILLER),
            _obs(("0101", name, 2024), (FILLER[0], FILLER[1], 2024)),
        )
        assert audit.height == 0

    def test_registry_rows_untouched(self):
        (d, c), name = next(iter(SCHOOL_NAME_OVERRIDES.items()))
        schools = pl.DataFrame(
            {"district_code": [d], "school_code": [c], "school_name": [name]}
        )
        obs = pl.DataFrame(
            {
                "district_code": [d],
                "school_code": [c],
                "school_name": [name + "zzz Annex"],
                "year": [2025],
            }
        )
        out, audit = repair_truncated_school_names(schools, obs)
        assert out["school_name"].item() == name
        assert audit.height == 0

    def test_rows_keys_order_and_other_columns_preserved(self):
        schools = _schools(
            ("0103", "Burghard Elem"),
            ("0101", "Plain Elementary School"),
            ("0102", "Lakeview-Fort Oglethorpe High Schoo"),
        ).with_columns(pl.Series("active", [False, True, None]))
        out, audit = repair_truncated_school_names(
            schools,
            _obs(
                ("0103", "Burghard Elementary School", 2015),
                ("0102", "Lakeview-Fort Oglethorpe High School", 2024),
            ),
        )
        assert out.columns == schools.columns
        assert out.select("district_code", "school_code", "active").equals(
            schools.select("district_code", "school_code", "active")
        )
        assert out["school_name"].to_list() == [
            "Burghard Elementary School",
            "Plain Elementary School",
            "Lakeview-Fort Oglethorpe High School",
        ]
        assert audit.columns == [
            "status",
            "district_code",
            "school_code",
            "school_name",
            "repaired_name",
            "evidence",
            "repaired_from",
            "note",
        ]
        for before, after in audit.select("school_name", "repaired_name").iter_rows():
            assert after.casefold().startswith(before.casefold())

    def test_no_audit_rows_gives_typed_empty_frame(self):
        out, audit = repair_truncated_school_names(
            _schools(("0101", "Plain Elementary School")), _obs()
        )
        assert audit.height == 0
        assert audit.schema["status"] == pl.Utf8


class TestSuffixOnlyExtension:
    @pytest.mark.parametrize(
        ("name", "longer"),
        [
            (
                "Ivy Preparatory Academy At Gwinnett",
                "Ivy Preparatory Academy At Gwinnett, Inc.",
            ),
            (
                "Department Of Juvenile Justice Bibb",
                "Department of Juvenile Justice Bibb ETC",
            ),
            ("Bright Futures Academy, In", "Bright Futures Academy, Inc."),
            ("Bright Futures Academy", "Bright Futures Academy LLC"),
            ("Bright Futures Academy", "Bright Futures Academy, Corp"),
            ("Bright Futures Academy", "Bright Futures Academy Etc."),
            # Seen only with punctuation ignored.
            ("Bright Futures Academy In", "Bright Futures Academy, Inc."),
            ("Bright Futures Acad. Center", "Bright Futures Acad Center, LLC"),
        ],
    )
    def test_suffix_only(self, name, longer):
        assert _adds_only_suffix(name, longer)

    @pytest.mark.parametrize(
        ("name", "longer"),
        [
            (
                "Morningstar Treatment Services, Inc",
                "Morningstar Treatment Services, Inc. Youth Estate",
            ),
            (
                "Lakeview-Fort Oglethorpe High Schoo",
                "Lakeview-Fort Oglethorpe High School",
            ),
            ("Incline Elementary Sc", "Incline Elementary School"),
            ("Morningstar Services In", "Morningstar Services, Inc. Youth Estate"),
        ],
    )
    def test_real_completion(self, name, longer):
        assert not _adds_only_suffix(name, longer)

    def test_suffix_only_spellings_left_alone_and_listed(self):
        _, audit, names = _repair(
            _schools(
                ("0101", "Ivy Preparatory Academy At Gwinnett"),
                ("0102", "Department Of Juvenile Justice Bibb"),
            ),
            _obs(("0101", "Ivy Preparatory Academy At Gwinnett, Inc.", 2017)),
            _ccd(("0102", "Department of Juvenile Justice Bibb ETC")),
        )
        assert names == {
            "0101": "Ivy Preparatory Academy At Gwinnett",
            "0102": "Department Of Juvenile Justice Bibb",
        }
        rows = audit.sort("school_code").to_dicts()
        assert [r["status"] for r in rows] == ["left_alone", "left_alone"]
        assert all("legal-entity suffix" in r["evidence"] for r in rows)
        assert rows[0]["note"].endswith("Gwinnett, Inc.")
        assert rows[1]["note"].endswith("Bibb ETC")
        assert all(r["repaired_name"] is None for r in rows)

    def test_real_completion_beats_a_later_suffix_only_spelling(self):
        cut = "Ivy Preparatory Academy At Gwinnett"
        _, audit, names = _repair(
            _schools(("0101", cut)),
            _obs(
                ("0101", cut + ", Inc.", 2017),
                ("0101", cut + " Campus", 2016),
            ),
        )
        assert names["0101"] == cut + " Campus"
        assert audit["status"].item() == "repaired"


class TestObservations:
    @pytest.fixture
    def scans(self):
        raw = pl.DataFrame(
            {
                "district_code": ["782-0410", "601", "601"],
                "school_code": ["410", "103", "ALL"],
                "school_name": ["Charter Academ", "Appling County High", "x"],
                "year": [2015, 2024, 2024],
            },
            schema_overrides={"year": pl.Int32},
        )
        gi_csv = pl.DataFrame(
            {
                "district_code": ["601", "601"],
                "school_code": [None, "103-Appling County High School"],
                "school_name": ["0410-Ignored Unless Key Exists", None],
                "year": [2026, 2026],
            },
            schema_overrides={"year": pl.Int32},
        )
        pre = pl.DataFrame(
            {
                "district_code": ["601"],
                "school_code": ["103"],
                "school_name": ["Appling Co High School"],
                "year": [2009],
            },
            schema_overrides={"year": pl.Int32},
        )
        return raw, pre, gi_csv

    def test_keys_formatted_like_build_schools(self, scans, monkeypatch):
        # The GaDOE registry and parent-coded lists name real keys this
        # synthetic bronze lacks.
        monkeypatch.setattr(
            build_dimensions,
            "_apply_school_registry",
            lambda s: s.with_columns(pl.lit(None, dtype=pl.Utf8).alias("former_names")),
        )
        monkeypatch.setattr(
            build_dimensions, "PARENT_CODED_SCHOOL_DUPLICATES", frozenset()
        )
        raw, pre, gi_csv = scans
        obs = school_name_observations(raw, pre, gi_csv)
        keys = set(obs.select("district_code", "school_code").iter_rows())
        assert keys == {("7820410", "0410"), ("601", "0103"), ("601", "0410")}
        names = set(obs.filter(pl.col("school_code") == "0103")["school_name"])
        assert names == {
            "Appling County High",
            "Appling County High School",
            "Appling Co High School",
        }
        built = set(
            build_schools(raw, pre2011_raw=pre, fallback_raw=gi_csv)
            .select("district_code", "school_code")
            .iter_rows()
        )
        assert built == keys

    def test_parent_coded_charter_rows_scanned_through_2017_only(self, monkeypatch):
        monkeypatch.setattr(
            build_dimensions,
            "_apply_school_registry",
            lambda s: s.with_columns(pl.lit(None, dtype=pl.Utf8).alias("former_names")),
        )
        raw = pl.DataFrame(
            {
                "district_code": ["783", "783", "782", "7830103"],
                "school_code": ["0103", "0103", "0999", "0103"],
                "school_name": [
                    "Statesboro STEAM Academy",
                    "CCAT High School",
                    "Later Parent Coded",
                    "Statesboro STEAM Academy",
                ],
                "year": [2017, 2025, 2025, 2025],
            },
            schema_overrides={"year": pl.Int32},
        )
        obs = school_name_observations(raw)
        assert sorted(obs.select("district_code", "school_code", "year").rows()) == [
            ("783", "0103", 2017),
            ("7830103", "0103", 2025),
        ]
        monkeypatch.setattr(
            build_dimensions, "PARENT_CODED_SCHOOL_DUPLICATES", frozenset()
        )
        built = build_schools(raw).select("district_code", "school_code", "school_name")
        names = {(d, s): n for d, s, n in built.iter_rows()}
        assert names == {
            ("783", "0103"): "Statesboro STEAM Academy",
            ("7830103", "0103"): "Statesboro STEAM Academy",
        }
        # A listed parent-coded key is left out; its 7-digit twin stays.
        monkeypatch.setattr(
            build_dimensions,
            "PARENT_CODED_SCHOOL_DUPLICATES",
            frozenset({("783", "0103")}),
        )
        built = build_schools(raw).select("district_code", "school_code")
        assert set(built.iter_rows()) == {("7830103", "0103")}

    @pytest.mark.parametrize(
        ("listed", "message"),
        [
            (("783", "0999"), "not in bronze [('783', '0999')]"),
            (("782", "0103"), "without a 7-digit twin [('782', '0103')]"),
        ],
    )
    def test_parent_coded_duplicates_must_match_bronze(
        self, monkeypatch, listed, message
    ):
        schools = pl.DataFrame(
            {
                "district_code": ["782", "783", "7830103"],
                "school_code": ["0103", "0103", "0103"],
                "school_name": ["A", "B", "B"],
            }
        )
        monkeypatch.setattr(
            build_dimensions, "PARENT_CODED_SCHOOL_DUPLICATES", frozenset({listed})
        )
        with pytest.raises(ValueError, match=re.escape(message)):
            build_dimensions._drop_parent_coded_duplicates(schools)


def _districts(*rows: tuple[str, str]) -> pl.DataFrame:
    """A districts frame: (district_code, district_name) rows, plus a column
    the repair must leave alone."""
    return pl.DataFrame(
        {
            "district_code": [c for c, _ in rows],
            "district_name": [n for _, n in rows],
            "district_type": ["state_charter"] * len(rows),
        }
    )


def _district_obs(*rows: tuple[str, str, int]) -> pl.DataFrame:
    return pl.DataFrame(
        {
            "district_code": [c for c, _, _ in rows],
            "district_name": [n for _, n, _ in rows],
            "year": [y for _, _, y in rows],
        },
        schema_overrides={"year": pl.Int32},
    )


class TestDistrictRepair:
    def test_charter_cuts_repaired_from_bronze_spellings(self):
        districts = _districts(
            ("7820614", "International Charter School Of Atl"),
            ("7830616", "Genesis Innovation Academy For Girl"),
            ("7830615", "Genesis Innovation Academy For Boys"),
            ("7820616", "Georgia School For Innovation And T"),
        )
        out, audit = repair_truncated_district_names(
            districts,
            _district_obs(
                ("7820614", "INTERNATIONAL CHARTER SCHOOL OF ATL", 2025),
                ("7820614", "International Charter School of Atlanta", 2019),
                ("7830616", "Genesis Innovation Academy for Girl", 2025),
                ("7830616", "Genesis Innovation Academy for Girls", 2021),
                ("7830615", "Genesis Innovation Academy for Boys", 2025),
                # The name's own last word must be whole somewhere.
                ("7820616", "Georgia School for Innovation and T", 2025),
                ("7820616", "Georgia School for Innovation and Technology", 2020),
                ("7820999", "Technology High School", 2020),
            ),
        )
        assert out.columns == districts.columns
        assert out["district_name"].to_list() == [
            "International Charter School Of Atlanta",
            "Genesis Innovation Academy For Girls",
            "Genesis Innovation Academy For Boys",
            "Georgia School For Innovation And Technology",
        ]
        assert audit.columns == [
            "status",
            "district_code",
            "district_name",
            "repaired_name",
            "evidence",
            "repaired_from",
            "note",
        ]
        repaired = audit.filter(pl.col("status") == "repaired")
        assert repaired["district_code"].to_list() == ["7820614", "7820616", "7830616"]
        assert set(repaired["repaired_from"]) == {"gosa"}
        # A complete 35-character name whose last word no other spelling
        # carries whole is listed for review, never changed.
        assert audit.filter(pl.col("status") == "left_alone").rows() == [
            (
                "left_alone",
                "7830615",
                "Genesis Innovation Academy For Boys",
                None,
                "35 characters, ends in a word fragment",
                None,
                None,
            )
        ]

    def test_left_alone_when_no_full_form(self):
        out, audit = repair_truncated_district_names(
            _districts(("7830634", "Georgia Fugees Academy Charter Scho")),
            _district_obs(("7830634", "GEORGIA FUGEES ACADEMY CHARTER SCHO", 2025)),
        )
        assert out["district_name"].item() == "Georgia Fugees Academy Charter Scho"
        row = audit.row(0, named=True)
        assert row["status"] == "left_alone"
        assert row["repaired_name"] is None

    def test_hardcoded_districts_untouched(self):
        code, (name, _, _) = next(iter(HARDCODED_DISTRICTS.items()))
        out, audit = repair_truncated_district_names(
            _districts((code, name)),
            _district_obs((code, name + "z Unit", 2025)),
        )
        assert out["district_name"].item() == name
        assert audit.height == 0

    def test_renamed_districts_untouched(self):
        code, name = next(iter(DISTRICT_NAME_RENAMES.items()))
        out, audit = repair_truncated_district_names(
            _districts((code, name[:-2])),
            _district_obs((code, name[:-2], 2025), (code, name + " Annex", 2024)),
        )
        assert out["district_name"].item() == name[:-2]
        assert audit.height == 0

    def test_prefixed_cut_repaired_with_punctuation_ignored(self):
        out, audit = repair_truncated_district_names(
            _districts(("7830612", "Southwest Georgia Stem Charter Acad")),
            _district_obs(
                ("7830612", "SOUTHWEST GEORGIA STEM CHARTER ACAD", 2026),
                (
                    "7830612",
                    "State Charter Schools II- Southwest Georgia S.T.E.M. Charter "
                    "Academy",
                    2024,
                ),
            ),
        )
        assert out["district_name"].item() == (
            "Southwest Georgia S.T.E.M. Charter Academy"
        )
        assert audit["evidence"].item() == "mid_word_ignoring_punctuation"


class TestDistrictRenames:
    def test_renames_applied_as_written(self):
        codes = list(DISTRICT_NAME_RENAMES)
        districts = _districts(*[(c, "Old Name") for c in codes], ("601", "Appling"))
        out = _apply_district_renames(districts)
        assert out.columns == [*districts.columns, "former_names"]
        assert out["district_code"].to_list() == [*codes, "601"]
        assert out["district_name"].to_list() == [
            *DISTRICT_NAME_RENAMES.values(),
            "Appling",
        ]
        # The replaced name is kept, so a lookup still finds it.
        assert out["former_names"].to_list() == [*(["Old Name"] * len(codes)), None]

    def test_missing_code_raises(self):
        with pytest.raises(ValueError, match="not in bronze"):
            _apply_district_renames(_districts(("601", "Appling")))

    def test_renames_never_touch_hardcoded_districts(self):
        assert not set(DISTRICT_NAME_RENAMES) & set(HARDCODED_DISTRICTS)

    @pytest.mark.parametrize(
        ("code", "name", "served"),
        [
            # Each container prefix the bronze uses comes off a charter code.
            ("7830644", "State Specialty Schools II- The Anchor School", "The Anchor School"),
            ("7820621", "State Specialty Schools I- Southern Rivers Completion High School", "Southern Rivers Completion High School"),
            ("7820112", "State Charter Schools- Scholars Academy Charter School", "Scholars Academy Charter School"),
            ("7830629", "State Charter Schools II- Harriet Tubman School Of Science & Technology", "Harriet Tubman School Of Science & Technology"),
            ("7830112", "Commission Charter Schools- Peachtree Hope Charter School", "Peachtree Hope Charter School"),
            # A container label is no school name; a bare name stays as it is.
            ("7830615", "State Charter Schools II- Genesis Innovation Academy For Boys- All Schools", None),
            ("7830633", "Delta STEAM Academy", None),
            # Only 782/783 codes: the state schools keep their own prefix.
            ("7991893", "State Schools- Atlanta Area School For The Deaf", None),
        ],
    )  # fmt: skip
    def test_charter_container_prefix_removed(self, code, name, served):
        districts = _apply_district_renames(
            _districts(*DISTRICT_NAME_RENAMES.items(), (code, name))
        )
        out = _strip_charter_container_prefixes(districts).row(-1, named=True)
        assert out["district_name"] == (served or name)
        # The prefixed name stays findable.
        assert out["former_names"] == (name if served else None)

    def test_prefix_strip_skips_renamed_and_hardcoded_codes(self):
        code, (name, _, _) = next(iter(HARDCODED_DISTRICTS.items()))
        districts = _apply_district_renames(
            _districts(*DISTRICT_NAME_RENAMES.items(), (code, name))
        )
        out = _strip_charter_container_prefixes(districts)
        assert out.equals(districts)

    def test_each_renamed_charter_school_is_renamed_alike(self):
        # A single-school charter district carries its school's name.
        for code, name in DISTRICT_NAME_RENAMES.items():
            assert SCHOOL_NAME_OVERRIDES[(code, code[-4:])] == name


class TestDistrictAdditions:
    def test_empty_list_adds_nothing(self, monkeypatch):
        monkeypatch.setattr(build_dimensions, "DISTRICTS_ADDED", {})
        districts = _districts(("7830653", "The Meliora School"), ("601", "Appling"))
        out = build_dimensions._apply_district_additions(districts)
        assert out.equals(districts.sort("district_code"))

    def test_code_bronze_carries_raises(self, monkeypatch):
        monkeypatch.setattr(build_dimensions, "DISTRICTS_ADDED", {"601": "Appling"})
        with pytest.raises(ValueError, match="already in bronze"):
            build_dimensions._apply_district_additions(_districts(("601", "Appling")))


def test_district_observations_format_codes_like_build_districts():
    raw = pl.DataFrame(
        {
            "district_code": ["782-0410", "601", "ALL", "601"],
            "district_name": ["Atlanta Heights Charte", "Appling County", "x", None],
            "year": [2015, 2024, 2024, 2024],
        },
        schema_overrides={"year": pl.Int32},
    )
    gi_csv = pl.DataFrame(
        {
            "district_code": ["7820410"],
            "district_name": ["Atlanta Heights Charter School"],
            "year": [2026],
        },
        schema_overrides={"year": pl.Int32},
    )
    pre = pl.DataFrame(
        {"district_code": ["61"], "district_name": ["Appling Co"], "year": [2009]},
        schema_overrides={"year": pl.Int32},
    )
    obs = district_name_observations(raw, gi_csv, pre)
    assert sorted(obs.rows()) == [
        ("061", "Appling Co", 2009),
        ("601", "Appling County", 2024),
        ("7820410", "Atlanta Heights Charte", 2015),
        ("7820410", "Atlanta Heights Charter School", 2026),
    ]

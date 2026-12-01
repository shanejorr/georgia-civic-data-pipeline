"""Tests for the DHS OHSS country-of-birth vocabulary (dhs_ohss/_countries.py).

The module is shared by ``new_permanent_residents`` and ``naturalizations``;
these tests pin its drift handling, its fail-closed behaviour and the served
enum both topics publish.
"""

from __future__ import annotations

import re
from pathlib import Path

import polars as pl
import pytest

from src.etl.immigration.dhs_ohss import _countries as c

BRONZE = Path("data/bronze/immigration/dhs_ohss")


class TestNormalizer:
    @pytest.mark.parametrize(
        ("label", "slug"),
        [
            ("Swaziland", "eswatini"),
            ("Eswatini (formerly Swaziland)", "eswatini"),
            ("Eswatini", "eswatini"),
            ("Macedonia", "north_macedonia"),
            ("North Macedonia (formerly Macedonia)", "north_macedonia"),
            ("North Macedonia", "north_macedonia"),
            ("Republic of Nauru", "nauru"),
            ("Nauru", "nauru"),
            ("Serbia and Montenegro (former)", "serbia_and_montenegro"),
            ("Serbia", "serbia"),
            ("Montenegro", "montenegro"),
            ("Soviet Union (former)", "soviet_union"),
            ("China, People's Republic", "china"),
            ("Korea, South", "south_korea"),
            ("Korea, North", "north_korea"),
            ("Congo, Democratic Republic", "congo_democratic_republic"),
            ("Congo, Republic", "congo_republic"),
            ("Cote d'Ivoire", "cote_divoire"),
            ("Virgin Islands, U.S.", "us_virgin_islands"),
            ("Guinea-Bissau", "guinea_bissau"),
            ("Saint Vincent and the Grenadines", "saint_vincent_and_the_grenadines"),
            ("United States", "united_states"),
            ("Puerto Rico", "puerto_rico"),
            ("All other countries2", "other"),
            ("Other2", "other"),
            ("Unknown", "unknown"),
            ("Stateless", "unknown"),
            ("Non-quota immigrant", "unknown"),
        ],
    )
    def test_country_labels(self, label, slug):
        assert c.country_slug(label) == slug

    def test_country_georgia_is_never_bare_georgia(self):
        assert c.country_slug("Georgia") == "georgia_country"
        assert "georgia" not in c.COUNTRY_SLUGS
        assert "georgia" not in c.COUNTRY_OF_BIRTH_VALUES

    def test_whitespace_and_case_are_normalised(self):
        assert c.country_slug("  Korea,   South ") == "south_korea"
        assert c.country_slug("MEXICO") == "mexico"

    def test_south_korea_matches_the_enforcement_vocabulary(self):
        from src.etl.immigration.deportation_data import _shared as sh

        assert c.country_slug("Korea, South") in set(sh.CITIZENSHIP_COUNTRIES.values())
        assert c.country_slug("China, People's Republic") in set(
            sh.CITIZENSHIP_COUNTRIES.values()
        )

    @pytest.mark.parametrize("label", ["Atlantis", "Total", "Africa", ""])
    def test_unseen_label_fails_closed(self, label):
        with pytest.raises(c.UnknownCountryLabelError):
            c.country_slug(label)
        with pytest.raises(c.UnknownCountryLabelError):
            c.served_country_map([label, "Mexico"])

    def test_null_label_raises_but_is_skipped_by_the_map(self):
        with pytest.raises(c.UnknownCountryLabelError):
            c.country_slug(None)
        assert c.served_country_map([None, "Mexico"]) == {"Mexico": "mexico"}

    def test_total_rows_are_detected(self):
        assert c.is_total_label("Total")
        assert c.is_total_label(" Total ")
        assert not c.is_total_label("Togo")
        assert not c.is_total_label(None)

    def test_slugs_are_snake_case(self):
        assert all(re.fullmatch(r"[a-z0-9_]+", s) for s in c.COUNTRY_SLUGS)

    def test_known_label_count(self):
        # 245 raw labels across the three sources, minus `Total`; the two
        # residual labels are stored footnote-free.
        assert len(c.KNOWN_LABELS) == 244


class TestServedVocabulary:
    def test_served_list_is_26_named_countries(self):
        assert len(c.SERVED_COUNTRIES) == 26
        assert len(set(c.SERVED_COUNTRIES)) == 26
        assert set(c.SERVED_COUNTRIES) <= c.COUNTRY_SLUGS
        assert c.COUNTRY_OF_BIRTH_VALUES[-2:] == [c.OTHER, c.UNKNOWN]
        assert c.ALL not in c.COUNTRY_OF_BIRTH_VALUES

    def test_served_values(self):
        assert c.served_country("Korea, South") == "south_korea"
        assert c.served_country("Latvia") == "other"
        assert c.served_country("Georgia") == "other"
        assert c.served_country("Other2") == "other"
        assert c.served_country("Stateless") == "unknown"

    def test_every_known_label_serves_inside_the_enum(self):
        served = set(c.COUNTRY_OF_BIRTH_VALUES)
        assert {c.served_country(label) for label in c.KNOWN_LABELS} == served

    def test_effective_map_is_per_raw_label(self):
        m = c.served_country_map(
            ["Mexico", "Latvia", "Latvia", None, "All other countries2", "Unknown"]
        )
        assert m == {
            "Mexico": "mexico",
            "Latvia": "other",
            "All other countries2": "other",
            "Unknown": "unknown",
        }

    def test_expr_maps_a_column(self):
        df = pl.DataFrame({"cob": ["India", "Swaziland", "Unknown", "Other2"]})
        out = df.select(c.country_of_birth_expr("cob", df["cob"].unique()))
        assert out["cob"].to_list() == ["india", "other", "unknown", "other"]


def _supp_labels(path: Path, sheet: str) -> list[str]:
    raw = pl.read_excel(path, sheet_name=sheet, has_header=False, infer_schema_length=0)
    first = raw.columns[0]
    labels = raw[first].to_list()
    start = labels.index("COUNTRY") + 1
    out = []
    for label in labels[start:]:
        if label is None or label.startswith(("Note", "Source")) or label[0].isdigit():
            break
        out.append(label)
    return out


@pytest.mark.data
@pytest.mark.parametrize(
    ("relpath", "sheet"),
    [
        (
            "new_permanent_residents/"
            "2026_0604_ohss_yearbook_lawful_permanent_residents_fy2024.xlsx",
            "LPRSuppTable 1",
        ),
        (
            "naturalizations/2026_0604_ohss_yearbook_naturalizations_fy2024.xlsx",
            "NATZSuppTable1",
        ),
    ],
)
def test_bronze_supplemental_country_blocks_all_map(relpath, sheet):
    path = BRONZE / relpath
    if not path.exists():
        pytest.skip(f"bronze not hydrated: {path}")
    labels = [lab for lab in _supp_labels(path, sheet) if not c.is_total_label(lab)]
    assert len(labels) >= 160
    mapped = c.served_country_map(labels)
    assert set(mapped.values()) <= set(c.COUNTRY_OF_BIRTH_VALUES)


# =============================================================================
# Region of birth (REGION block, served by both OHSS topics)
# =============================================================================


class TestRegionOfBirth:
    def test_seven_regions_snake_case(self):
        assert list(c.REGION_OF_BIRTH_MAP) == [
            "Africa",
            "Asia",
            "Europe",
            "North America",
            "Oceania",
            "South America",
            "Unknown",
        ]
        assert c.REGION_OF_BIRTH_PARTS == list(c.REGION_OF_BIRTH_MAP.values())
        assert all(re.fullmatch(r"[a-z_]+", v) for v in c.REGION_OF_BIRTH_PARTS)

    def test_unknown_is_the_country_axis_unknown(self):
        assert c.REGION_OF_BIRTH_MAP["Unknown"] == c.UNKNOWN

    def test_north_america_is_not_the_acs_northern_america(self):
        assert c.REGION_OF_BIRTH_MAP["North America"] == "north_america"

    def test_naturalizations_serves_the_same_enum(self):
        # naturalizations keeps a local copy; the two topics must not drift.
        from src.etl.immigration.dhs_ohss.naturalizations import transform as natz

        assert natz.REGION_OF_BIRTH_MAP == c.REGION_OF_BIRTH_MAP


def _supp_region_labels(path: Path, sheet: str) -> list[str]:
    raw = pl.read_excel(path, sheet_name=sheet, has_header=False, infer_schema_length=0)
    labels = [(v or "").strip() for v in raw[raw.columns[0]].to_list()]
    start, end = labels.index("REGION") + 1, labels.index("COUNTRY")
    return [lab for lab in labels[start:end] if lab and not c.is_total_label(lab)]


@pytest.mark.data
@pytest.mark.parametrize(
    ("relpath", "sheet"),
    [
        (
            "new_permanent_residents/"
            "2026_0604_ohss_yearbook_lawful_permanent_residents_fy2024.xlsx",
            "LPRSuppTable 1",
        ),
        (
            "naturalizations/2026_0604_ohss_yearbook_naturalizations_fy2024.xlsx",
            "NATZSuppTable1",
        ),
    ],
)
def test_bronze_supplemental_region_blocks_match_the_map(relpath, sheet):
    path = BRONZE / relpath
    if not path.exists():
        pytest.skip(f"bronze not hydrated: {path}")
    assert _supp_region_labels(path, sheet) == list(c.REGION_OF_BIRTH_MAP)

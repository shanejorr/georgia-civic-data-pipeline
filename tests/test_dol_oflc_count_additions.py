"""Tests for the 2026-09-25 additions to the served DOL OFLC count topics.

- h2b_certifications 1.1.0: the ``nature_of_need`` categorical (strict map) and
  the pinned SOC ranking that names the five ``soc_occupation`` values.
- h2a_certifications 1.1.0: ``num_workers_needed``, NULL in any cell holding an
  application that left TOTAL_WORKERS_NEEDED blank, 0 on an empty cell.
"""

from __future__ import annotations

import polars as pl
import pytest

from src.etl.immigration.dol_oflc.h2a_certifications import transform as h2a
from src.etl.immigration.dol_oflc.h2b_certifications import transform as h2b
from src.utils.transformers import TransformManifest


def _manifest(tmp_path) -> TransformManifest:
    return TransformManifest(topic="t", bronze_dir=tmp_path, gold_dir=tmp_path)


class TestH2bNatureOfNeed:
    def _apps(self, values):
        return pl.DataFrame(
            {
                "year": [2025] * len(values),
                "CASE_NUMBER": [f"c{i}" for i in range(len(values))],
                "NATURE_OF_TEMPORARY_NEED": values,
            }
        )

    def test_every_source_value_maps(self, tmp_path):
        apps = self._apps(["Seasonal", " Peakload ", "One-Time Occurrence"])
        out = h2b.map_nature_of_need(apps, _manifest(tmp_path))
        assert out["nature_of_need"].to_list() == [
            "seasonal",
            "peakload",
            "one_time_occurrence",
        ]
        assert set(h2b.NATURE_OF_NEED_VALUES) == {
            "all",
            *h2b.NATURE_OF_NEED_MAP.values(),
        }

    def test_a_blank_or_new_value_stops_the_run(self, tmp_path):
        with pytest.raises(ValueError, match="NATURE_OF_TEMPORARY_NEED"):
            h2b.map_nature_of_need(self._apps(["Seasonal", None]), _manifest(tmp_path))
        with pytest.raises(pl.exceptions.InvalidOperationError):
            h2b.map_nature_of_need(self._apps(["Emergency"]), _manifest(tmp_path))

    def test_four_categoricals_stay_within_the_domain_budget(self):
        assert len(h2b.CATEGORICALS) == 4
        assert h2b.STATE_CELLS_PER_YEAR == 6 * 7 * 5 * 5 <= h2b.CATEGORICAL_BUDGET


class TestH2bSocRanking:
    def test_the_named_five_are_the_pinned_top_five_in_order(self):
        top5 = [c for c, _ in h2b.EXPECTED_SOC_RANKING[:5]]
        assert top5 == list(h2b.SOC_OCCUPATION_CODES)

    def test_the_pin_is_a_strict_ranking_with_its_runner_up(self):
        counts = [n for _, n in h2b.EXPECTED_SOC_RANKING]
        assert counts == sorted(counts, reverse=True)
        assert len(set(counts)) == len(counts)
        sixth = h2b.EXPECTED_SOC_RANKING[5][0]
        assert sixth not in h2b.SOC_OCCUPATION_CODES

    def test_the_ranking_check_names_all_five(self):
        check = h2b._soc_ranking_check()
        for name in h2b.SOC_OCCUPATION_CODES.values():
            assert f"'{name}'" in check["query"]


class TestH2aWorkersNeeded:
    def _cells(self, needed):
        apps = pl.DataFrame(
            {
                "year": [2020] * len(needed),
                "_certified": [1] * len(needed),
                "_requested": [1] * len(needed),
                "_needed": pl.Series(needed, dtype=pl.Int64),
            }
        )
        return apps.group_by("year").agg(h2a.COUNT_AGGS)

    def test_sum_when_every_application_reports_it(self):
        assert self._cells([3, 4])[h2a.NEEDED].to_list() == [7]

    def test_null_when_any_application_left_it_blank(self):
        assert self._cells([3, None])[h2a.NEEDED].to_list() == [None]

    def test_empty_cell_is_zero_not_null(self):
        filled = pl.DataFrame(
            {
                "num_applications": [0, 2, 1],
                h2a.NEEDED: pl.Series([None, None, 5], dtype=pl.Int64),
            }
        )
        out = h2a._zero_needed_on_empty_cells(filled)
        assert out[h2a.NEEDED].to_list() == [0, None, 5]

    def test_needed_is_appended_after_the_served_columns(self):
        served = [
            "num_positions_certified",
            "num_positions_requested",
            "num_applications",
        ]
        assert h2a.COUNT_METRICS == served
        assert h2a.STANDARD_COLUMNS[-2:] == [h2a.NEEDED, "detail_level"]

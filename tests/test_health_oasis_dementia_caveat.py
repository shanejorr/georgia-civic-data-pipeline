"""The 2026-10-29 helper pass: shared prose in ``_rate_topic`` and ``_ypll``."""

from src.etl.health.oasis import _rate_topic as rt
from src.etl.health.oasis import _ypll as yp


def test_second_move_figures_match_dementia_deaths():
    # dementia_deaths pins the senile degeneration (G31.1) deaths and the
    # Alzheimer's rates on its own gold; the cause and YPLL topics quote them.
    from src.etl.health.oasis.dementia_deaths import transform as dementia

    first, last = rt.DEMENTIA_SECOND_MOVE_YEARS
    assert (dementia.SENILE[first], dementia.SENILE[last]) == (
        rt.DEMENTIA_SECOND_MOVE_SENILE
    )
    assert dementia.SENILE_RATE_YEARS == rt.DEMENTIA_SECOND_MOVE_RATE_YEARS
    assert (
        dementia.SENILE_RATES["alzheimers_disease"]
        == rt.DEMENTIA_SECOND_MOVE_ALZHEIMERS_RATE
    )


def test_second_move_sentences():
    text = rt.dementia_second_move_sentence("other_nervous_system_diseases", (1, 2))
    assert "G31.1" in text and "3,947 in 2025" in text
    assert "rose from 1 in 2013 to 2 in 2025" in text
    assert text.endswith("as a trend after 2013.")
    assert "rose from" not in rt.dementia_second_move_sentence("all_other_causes")
    ypll = yp.dementia_second_move_ypll_sentence("all_other_causes")
    assert "2,155.5 years in 2018" in ypll and ypll.endswith("after 2013.")
    pins = rt.dementia_second_move_pins({"x": (1, 2)})
    assert [p["year"] for p in pins] == [2018, 2025, 2013, 2025]
    assert [p["year"] for p in yp.dementia_second_move_ypll_pins()] == [2018, 2025]


def test_population_sentences_keep_the_constants():
    assert rt.population_sentence() == rt.POPULATION_SENTENCE
    assert "num_discharges / num_population x 100,000" in rt.population_sentence(
        "num_discharges"
    )
    assert "crude rate, in every setting)" in rt.population_sentence(
        "num_visits", qualifier=", in every setting"
    )
    assert rt.no_population_sentence() == rt.NO_POPULATION_SENTENCE
    coded = rt.no_population_sentence(adjusted_coded=True)
    assert "withholds the age-adjusted rate itself" in coded


def test_ypll_code_3_names_deaths():
    assert "deaths in the cause exceed" in yp.RATE_CODE_REASONS[-3]

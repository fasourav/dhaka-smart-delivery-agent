# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_bayes.py - Bayes test cases
# ------------------------------------------------------------

"""M08. The worked Bayes example and certainty factors."""

import pytest

from modules.uncertainty.bayes import cf_combine, load_params, posterior_late


@pytest.fixture
def params():
    return load_params()


def test_posteriors(params):
    def post(rain, rush):
        return posterior_late(params, rain, rush)["posterior"]

    assert post(True, True) == pytest.approx(0.7500, abs=1e-4)
    assert post(True, False) == pytest.approx(0.3553, abs=1e-4)
    assert post(False, True) == pytest.approx(0.3333, abs=1e-4)
    assert post(False, False) == pytest.approx(0.0841, abs=1e-4)
    assert post(True, None) == pytest.approx(0.5625, abs=1e-4)


def test_probabilities_sum_to_one(params):
    for rain in (True, False, None):
        for rush in (True, False, None):
            result = posterior_late(params, rain, rush)
            on_time = result["on_time_term"] / result["evidence"]
            assert 0 <= result["posterior"] <= 1
            assert result["posterior"] + on_time == pytest.approx(1.0, abs=1e-9)


def test_certainty_factors():
    assert cf_combine(0.6, 0.5) == pytest.approx(0.8, abs=1e-9)
    assert cf_combine(0.6, -0.4) == pytest.approx(0.333, abs=1e-3)
    assert cf_combine(-0.2, -0.3) == pytest.approx(-0.2 + -0.3 * (1 - 0.2), abs=1e-9)

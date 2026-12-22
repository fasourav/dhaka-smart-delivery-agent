# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_fuzzy.py - Fuzzy delay test cases
# ------------------------------------------------------------

"""M09. Centroid delays from the worked example, plus the sanity checks."""

import pytest

from modules.fuzzy.delay_fis import DelayFIS, trap, tri


@pytest.fixture(scope="module")
def fis():
    return DelayFIS()


@pytest.mark.parametrize(
    ("traffic", "hour", "expected"),
    [
        (40, 8, 36.7),
        (55, 11, 22.4),
        (70, 18.5, 46.8),
        (85, 9, 48.3),
        (20, 3, 5.4),
        (50, 13, 22.3),
    ],
)
def test_worked_delays(fis, traffic, hour, expected):
    assert fis.estimate(traffic, hour) == pytest.approx(expected, abs=0.1)


def test_explain_the_40_at_8_example(fis):
    detail = fis.explain(40, 8)
    assert detail["traffic_membership"]["medium"] == pytest.approx(0.5, abs=1e-9)
    assert detail["traffic_membership"]["low"] == pytest.approx(0.0, abs=1e-9)
    assert detail["hour_membership"]["rush"] == pytest.approx(0.5, abs=1e-9)
    assert detail["hour_membership"]["normal"] == pytest.approx(0.5, abs=1e-9)
    fired = {
        (rule["traffic"], rule["time"], rule["out"])
        for rule in detail["fired"]
        if rule["strength"] > 0
    }
    assert ("medium", "normal", "medium") in fired
    assert ("medium", "rush", "long") in fired


def test_output_range_and_clipping(fis):
    for traffic in (-10, 0, 50, 100, 150):
        for hour in (-1, 0, 8, 13, 18.5, 23, 30):
            delay = fis.estimate(traffic, hour)
            assert 0 <= delay <= 60


def test_rush_is_at_least_normal_and_dips_are_small(fis):
    for traffic in range(0, 101, 10):
        assert fis.estimate(traffic, 9) + 1e-6 >= fis.estimate(traffic, 13) - 1.0
    # A rise in traffic may dip by at most 1 minute (known Mamdani side effect).
    for hour in (8, 13, 18.5):
        previous = fis.estimate(0, hour)
        for traffic in range(5, 101, 5):
            current = fis.estimate(traffic, hour)
            assert current >= previous - 1.0
            previous = current


def test_membership_matches_scikit_fuzzy():
    import numpy as np
    import skfuzzy as fuzz

    xs = np.linspace(0, 100, 21)
    ours = np.array([tri(float(x), 30, 50, 70) for x in xs])
    assert np.allclose(ours, fuzz.trimf(xs, [30, 50, 70]))
    ours_trap = np.array([trap(float(x), 0, 0, 20, 40) for x in xs])
    assert np.allclose(ours_trap, fuzz.trapmf(xs, [0, 0, 20, 40]))

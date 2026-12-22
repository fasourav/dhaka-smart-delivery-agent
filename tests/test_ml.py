# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_ml.py - Machine learning test cases
# ------------------------------------------------------------

"""M10. The 1,200-row synthetic history and the three classifiers."""

import pytest

from modules.ml.predict import predict_late_proba, train_and_save
from modules.ml.simulate_history import simulate_history
from modules.ml.train import build_model, train_and_evaluate


def test_history_is_repeatable_and_large(tmp_path):
    first = tmp_path / "a.csv"
    second = tmp_path / "b.csv"
    frame_a = simulate_history(1200, 2026, str(first))
    frame_b = simulate_history(1200, 2026, str(second))
    assert first.read_bytes() == second.read_bytes()
    assert len(frame_a) == 1200
    assert frame_a.equals(frame_b)
    late = int(frame_a["late"].sum())
    assert 0.15 <= late / 1200 <= 0.45
    assert late == 321
    row = frame_a.iloc[0]
    assert row["area"] == "Mohakhali"
    assert row["distance"] == pytest.approx(9.2)
    assert int(row["traffic"]) == 31
    assert int(row["hour"]) == 14
    assert int(row["late"]) == 0


def test_reference_metrics():
    frame = simulate_history(1200, 2026, path=None)
    metrics = train_and_evaluate(frame, seed=7).set_index("key")
    # Locked from a fresh training run on the OSRM distances and seed 2026.
    assert metrics.loc["dt", "accuracy"] == pytest.approx(0.800, abs=1e-4)
    assert int(metrics.loc["dt", "tp"]) == 28
    assert int(metrics.loc["nb", "tp"]) == 33
    assert metrics.loc["nb", "accuracy"] == pytest.approx(0.858333, abs=1e-4)
    assert metrics.loc["nn", "accuracy"] == pytest.approx(0.845833, abs=1e-4)
    assert int(metrics.loc["nn", "tp"]) == 45
    assert metrics.loc["nb", "accuracy"] > metrics.loc["majority", "accuracy"]
    assert metrics.loc["dt", "accuracy"] > metrics.loc["majority", "accuracy"]


def test_predict_orders_a_hard_trip_above_an_easy_one():
    train_and_save()
    hard = predict_late_proba(
        {"distance": 18, "traffic": 90, "weather": 2, "hour": 18, "priority": 0}
    )
    easy = predict_late_proba(
        {"distance": 2, "traffic": 10, "weather": 0, "hour": 3, "priority": 1}
    )
    assert 0.0 <= easy <= 1.0
    assert 0.0 <= hard <= 1.0
    assert hard > easy


def test_pipeline_fits():
    frame = simulate_history(40, 2026, path=None)
    model = build_model("nb")
    model.fit(
        frame[["distance", "traffic", "weather", "hour", "rush", "priority"]],
        frame["late"],
    )
    proba = model.predict_proba(
        frame[["distance", "traffic", "weather", "hour", "rush", "priority"]]
    )
    assert len(proba) == 40
    assert 0.0 <= proba[0][1] <= 1.0

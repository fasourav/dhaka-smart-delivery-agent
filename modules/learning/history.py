# ------------------------------------------------------------
# Owner: Hamim (Part 3 - Uncertainty, Learning, Utility, Game Search & Chat)
# File: modules/learning/history.py - Append a day's outcomes and retrain
# Retrains Hamim's ML models after Fardin's simulated day
# ------------------------------------------------------------

"""Append one simulated day's outcomes and retrain the fast classifiers.

The rows are still synthetic. 'Actual' lateness is drawn from the plan's own
P(late) with a fixed seed, so a second run of the same day matches the first.
That is a teaching stand-in for a rider tapping 'delivered late' on a phone.

Decision tree and Naive Bayes are retrained after every day (they finish
quickly). The neural net is retrained when you ask for it, on the Machine
Learning page or with retrain_neural_net().
"""

from __future__ import annotations

import random

import pandas as pd

from agent.models import AgentPlan
from modules.ml.train import _confusion, _rows, fit_models, probability, train_test_split
from modules.uncertainty.bayes import is_rush_hour


def outcomes_from_plan(plan: AgentPlan, conditions, seed: int) -> pd.DataFrame:
    """One row per order. `late` is a seeded coin-flip at that order's P(late)."""
    rng = random.Random(seed)
    rows = []
    for order in plan.orders:
        probability_late = (
            order.p_late_nn if order.p_late_nn is not None else order.p_late_bayes or 0.3
        )
        late = 1 if rng.random() < probability_late else 0
        rush = 1 if is_rush_hour(conditions.hour) else 0
        rows.append(
            {
                "distance": float(order.distance_km or 0.0),
                "traffic": float(conditions.traffic),
                "weather": 1 if conditions.rain else 0,
                "hour": int(conditions.hour),
                "rush": rush,
                "priority": 1 if order.priority in {"URGENT", "HIGH"} else 0,
                "late": late,
                "area": order.area,
                "order_id": order.order_id,
            }
        )
    return pd.DataFrame(rows)


def append_day(history: pd.DataFrame, day_rows: pd.DataFrame) -> pd.DataFrame:
    """Stack the new day under the history. Columns follow the history file."""
    if history is None or len(history) == 0:
        return day_rows.reset_index(drop=True)
    return pd.concat([history, day_rows], ignore_index=True)


def retrain_fast(history: pd.DataFrame, seed: int = 7) -> dict:
    """Retrain the decision tree and Naive Bayes. Returns test accuracy for each."""
    if len(history) < 20 or history["late"].nunique() < 2:
        return {"tree": None, "nb": None, "rows": len(history)}
    train, test = train_test_split(history, 0.8, seed)
    models = fit_models(_rows(train), seed=11, include_nn=False)
    # Skip the neural net that fit_models also built; score only the fast two.
    scores = {}
    for name in ("tree", "nb"):
        probabilities = [probability(models, name, row) for row in _rows(test)]
        scores[name] = _confusion(probabilities, _rows(test))["accuracy"]
    scores["rows"] = len(history)
    return scores


def accuracy_over_days(history: pd.DataFrame, day_size: int, seed: int = 7) -> list[dict]:
    """Retrain after each extra day, starting from the first 80% of the file as day 0.

    `day_size` is how many rows were appended per simulated day (the tail).
    """
    if day_size <= 0 or len(history) <= day_size:
        score = retrain_fast(history, seed)
        return [{"day": 0, **score}]
    base_len = len(history) - day_size
    # Walk backwards one day at a time is awkward. The caller passes the history
    # AFTER the append and the number of new rows. We report two points:
    # before those rows, and after.
    before = retrain_fast(history.iloc[:base_len].reset_index(drop=True), seed)
    after = retrain_fast(history, seed)
    return [{"day": 0, **before}, {"day": 1, **after}]

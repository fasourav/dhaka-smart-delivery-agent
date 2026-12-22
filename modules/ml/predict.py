# ------------------------------------------------------------
# Owner: Hamim (Part 3 - Uncertainty, Learning, Utility, Game Search & Chat)
# File: modules/ml/predict.py - Load a saved model and return P(late)
# ------------------------------------------------------------

"""Load a saved neural net (or another model) and return P(late) for one delivery.

If the file is missing, this module trains the models from data/deliveries.csv
(or generates that file) and saves them. The agent controller catches a
failure here and falls back to Bayes.
"""

from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd

from modules.ml.simulate_history import simulate_history
from modules.ml.train import fit_models, probability, train_test_split
from modules.ml.train import _rows
from modules.paths import project_root, resolve_path
from modules.uncertainty.bayes import is_rush_hour

MODEL_PATH = "models/late_classifiers.joblib"


def model_file(path: str = MODEL_PATH) -> Path:
    candidate = Path(path)
    if candidate.is_file():
        return candidate
    return project_root() / path


def train_and_save(csv_path: str = "data/deliveries.csv", model_path: str = MODEL_PATH) -> dict:
    """Fit on the prototype split and write models/*.joblib. Returns the model dict."""
    data_path = resolve_path(csv_path)
    if data_path.is_file():
        frame = pd.read_csv(data_path)
    else:
        frame = simulate_history(1200, 2026, csv_path)
    train, _test = train_test_split(frame, 0.8, 7)
    models = fit_models(_rows(train))
    destination = project_root() / model_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(models, destination)
    return models


def load_models(model_path: str = MODEL_PATH) -> dict:
    path = model_file(model_path)
    if not path.is_file():
        return train_and_save(model_path=model_path)
    return joblib.load(path)


def predict_late_proba(features: dict, model_name: str = "nn") -> float:
    """P(late) in [0, 1]. Missing rush is filled in from the hour."""
    row = {
        "distance": float(features["distance"]),
        "traffic": float(features["traffic"]),
        "weather": int(features["weather"]),
        "hour": int(features["hour"]),
        "priority": int(features["priority"]),
        "late": 0,
    }
    if "rush" in features and features["rush"] is not None:
        row["rush"] = int(features["rush"])
    else:
        row["rush"] = 1 if is_rush_hour(row["hour"]) else 0
    models = load_models()
    value = probability(models, model_name, row)
    if value < 0.0 or value > 1.0:
        raise RuntimeError(f"Probability out of range: {value}")
    return float(value)

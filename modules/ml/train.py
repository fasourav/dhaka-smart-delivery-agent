# ------------------------------------------------------------
# Owner: Hamim (Part 3 - Uncertainty, Learning, Utility, Game Search & Chat)
# File: modules/ml/train.py - Train the three late/on-time classifiers
# ------------------------------------------------------------

"""M10. Three late/on-time classifiers, trained the same way as the prototype.

1. Decision tree (CART, Gini). At every node, try a threshold on each feature
   and keep the split with the lowest weighted Gini. Stop at depth 4 or when
   a leaf would have fewer than 5 rows. Ties keep the first split found.
2. Naive Bayes. Gaussian for distance, traffic and hour. Categorical with
   Laplace smoothing for weather, rush and priority. The class is the one
   with the higher log probability.
3. Neural network, 6 inputs -> 8 tanh units -> 1 sigmoid. Trained with
   stochastic gradient descent, learning rate 0.1, 300 epochs, seed 11.
   Inputs are divided by 20, 100, 2, 24, 1, 1 so they sit near 0..1.

The 80/20 split shuffles with mulberry32 seed 7 (not a stratified split).
That is what the HTML mockup does, and it is why the confusion matrices match
that recipe. A stratified split would be fairer and is reported by the
experiment script; it will not reproduce those exact cells.

build_model() wraps the same learners in a scikit-learn Pipeline so the
shared function signature is kept.
"""

from __future__ import annotations

import math
from typing import Literal

import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.pipeline import Pipeline

from modules.rng_util import fisher_yates, mulberry32

FEATURES = ["distance", "traffic", "weather", "hour", "rush", "priority"]
NUMERIC = ["distance", "traffic", "hour"]
CATEGORICAL = {"weather": 3, "rush": 2, "priority": 2}
NORM = {
    "distance": 20.0,
    "traffic": 100.0,
    "weather": 2.0,
    "hour": 24.0,
    "rush": 1.0,
    "priority": 1.0,
}


def train_test_split(frame: pd.DataFrame, ratio: float = 0.8, seed: int = 7):
    """Shuffle like the prototype and cut the first ratio as the training set."""
    rng = mulberry32(seed)
    order = fisher_yates(list(range(len(frame))), rng)
    shuffled = frame.iloc[order].reset_index(drop=True)
    cut = int(round(len(shuffled) * ratio))
    return shuffled.iloc[:cut].reset_index(drop=True), shuffled.iloc[cut:].reset_index(drop=True)


def _gini(rows: list[dict]) -> float:
    if not rows:
        return 0.0
    positive = sum(row["late"] for row in rows) / len(rows)
    return 1.0 - positive * positive - (1.0 - positive) * (1.0 - positive)


def _build_tree(rows: list[dict], depth: int = 0, max_depth: int = 4, min_leaf: int = 5) -> dict:
    positive = sum(row["late"] for row in rows)
    node = {
        "n": len(rows),
        "pos": positive,
        "p": (positive / len(rows)) if rows else 0.0,
        "gini": _gini(rows),
        "leaf": False,
    }
    if depth >= max_depth or len(rows) < 2 * min_leaf or positive == 0 or positive == len(rows):
        node["leaf"] = True
        return node
    best = None
    for feature in FEATURES:
        values = sorted({row[feature] for row in rows})
        for index in range(len(values) - 1):
            threshold = (values[index] + values[index + 1]) / 2.0
            left = [row for row in rows if row[feature] <= threshold]
            right = [row for row in rows if row[feature] > threshold]
            if len(left) < min_leaf or len(right) < min_leaf:
                continue
            impurity = (len(left) * _gini(left) + len(right) * _gini(right)) / len(rows)
            if best is None or impurity < best["g"] - 1e-12:
                best = {"f": feature, "th": threshold, "g": impurity, "L": left, "R": right}
    if best is None or best["g"] >= node["gini"] - 1e-9:
        node["leaf"] = True
        return node
    node["f"] = best["f"]
    node["th"] = best["th"]
    node["left"] = _build_tree(best["L"], depth + 1, max_depth, min_leaf)
    node["right"] = _build_tree(best["R"], depth + 1, max_depth, min_leaf)
    return node


def _tree_prob(tree: dict, row: dict) -> float:
    node = tree
    while not node["leaf"]:
        node = node["left"] if row[node["f"]] <= node["th"] else node["right"]
    return node["p"]


def tree_text(tree: dict, pad: str = "") -> str:
    """A readable tree, for the Machine Learning page."""
    if tree["leaf"]:
        label = "LATE" if tree["p"] >= 0.5 else "ON TIME"
        return f"{pad}-> {label}  ({tree['pos']}/{tree['n']} late)\n"
    threshold = tree["th"]
    feature = tree["f"]
    text = f"{pad}if {feature} <= {threshold:.2f}:\n"
    text += tree_text(tree["left"], pad + "|   ")
    text += f"{pad}else ({feature} > {threshold:.2f}):\n"
    text += tree_text(tree["right"], pad + "    ")
    return text


def _train_nb(rows: list[dict]) -> dict:
    model = {"prior": {}, "num": {}, "cat": {}}
    for label in (0, 1):
        subset = [row for row in rows if row["late"] == label]
        model["prior"][label] = len(subset) / len(rows)
        model["num"][label] = {}
        model["cat"][label] = {}
        for feature in NUMERIC:
            mean = sum(row[feature] for row in subset) / len(subset)
            variance = sum((row[feature] - mean) ** 2 for row in subset) / len(subset) + 1e-6
            model["num"][label][feature] = {"mu": mean, "sd": math.sqrt(variance)}
        for feature, levels in CATEGORICAL.items():
            counts = []
            for level in range(levels):
                hits = sum(1 for row in subset if row[feature] == level)
                counts.append((hits + 1) / (len(subset) + levels))
            model["cat"][label][feature] = counts
    return model


def _nb_prob(model: dict, row: dict) -> float:
    def log_prob(label: int) -> float:
        total = math.log(model["prior"][label])
        for feature in NUMERIC:
            mean = model["num"][label][feature]["mu"]
            sd = model["num"][label][feature]["sd"]
            total += -0.5 * ((row[feature] - mean) / sd) ** 2 - math.log(
                sd * math.sqrt(2 * math.pi)
            )
        for feature in CATEGORICAL:
            total += math.log(model["cat"][label][feature][int(row[feature])])
        return total

    late = log_prob(1)
    on_time = log_prob(0)
    biggest = max(late, on_time)
    late_exp = math.exp(late - biggest)
    on_time_exp = math.exp(on_time - biggest)
    return late_exp / (late_exp + on_time_exp)


def _as_vector(row: dict) -> list[float]:
    return [row[feature] / NORM[feature] for feature in FEATURES]


def _train_nn(
    rows: list[dict], hidden: int = 8, epochs: int = 300, lr: float = 0.1, seed: int = 11
) -> dict:
    rng = mulberry32(seed)
    width = len(FEATURES)
    weights_in = [[rng() - 0.5 for _ in range(width)] for _ in range(hidden)]
    bias_hidden = [0.0] * hidden
    weights_out = [rng() - 0.5 for _ in range(hidden)]
    bias_out = 0.0
    loss_curve = []
    order = list(range(len(rows)))
    for _epoch in range(epochs):
        order = fisher_yates(order, rng)
        loss = 0.0
        for index in order:
            row = rows[index]
            inputs = _as_vector(row)
            hidden_values = []
            for unit in range(hidden):
                total = bias_hidden[unit]
                for i, value in enumerate(inputs):
                    total += weights_in[unit][i] * value
                hidden_values.append(math.tanh(total))
            logit = bias_out
            for unit in range(hidden):
                logit += hidden_values[unit] * weights_out[unit]
            prediction = 1.0 / (1.0 + math.exp(-logit))
            target = row["late"]
            loss += -(
                target * math.log(prediction + 1e-9)
                + (1 - target) * math.log(1 - prediction + 1e-9)
            )
            delta = prediction - target
            for unit in range(hidden):
                hidden_delta = delta * weights_out[unit] * (1 - hidden_values[unit] ** 2)
                weights_out[unit] -= lr * delta * hidden_values[unit]
                for i, value in enumerate(inputs):
                    weights_in[unit][i] -= lr * hidden_delta * value
                bias_hidden[unit] -= lr * hidden_delta
            bias_out -= lr * delta
        loss_curve.append(loss / len(rows))
    return {
        "W1": weights_in,
        "b1": bias_hidden,
        "W2": weights_out,
        "b2": bias_out,
        "loss": loss_curve,
        "hidden": hidden,
    }


def _nn_prob(model: dict, row: dict) -> float:
    inputs = _as_vector(row)
    hidden_values = []
    for unit, weights in enumerate(model["W1"]):
        total = model["b1"][unit]
        for value, weight in zip(inputs, weights):
            total += weight * value
        hidden_values.append(math.tanh(total))
    logit = model["b2"]
    for value, weight in zip(hidden_values, model["W2"]):
        logit += value * weight
    return 1.0 / (1.0 + math.exp(-logit))


def _rows(frame: pd.DataFrame) -> list[dict]:
    records = frame.to_dict(orient="records")
    cleaned = []
    for record in records:
        cleaned.append(
            {
                "distance": float(record["distance"]),
                "traffic": float(record["traffic"]),
                "weather": int(record["weather"]),
                "hour": int(record["hour"]),
                "rush": int(record["rush"]),
                "priority": int(record["priority"]),
                "late": int(record["late"]),
            }
        )
    return cleaned


def _confusion(probabilities: list[float], rows: list[dict]) -> dict:
    matrix = {"tp": 0, "tn": 0, "fp": 0, "fn": 0}
    for probability, row in zip(probabilities, rows):
        predicted = 1 if probability >= 0.5 else 0
        actual = row["late"]
        if predicted == 1 and actual == 1:
            matrix["tp"] += 1
        elif predicted == 0 and actual == 0:
            matrix["tn"] += 1
        elif predicted == 1 and actual == 0:
            matrix["fp"] += 1
        else:
            matrix["fn"] += 1
    total = len(rows) or 1
    accuracy = (matrix["tp"] + matrix["tn"]) / total
    precision = matrix["tp"] / max(1, matrix["tp"] + matrix["fp"])
    recall = matrix["tp"] / max(1, matrix["tp"] + matrix["fn"])
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "accuracy": accuracy,
        "precision_late": precision,
        "recall_late": recall,
        "f1_late": f1,
        **matrix,
    }


def fit_models(train_rows: list[dict], seed: int = 11, include_nn: bool = True) -> dict:
    """Train the classifiers on a list of row dicts.

    `include_nn=False` skips the neural net. The day-by-day loop uses that so
    a retrain finishes while someone is watching. The Machine Learning page
    still trains all three.
    """
    models = {"tree": _build_tree(train_rows), "nb": _train_nb(train_rows)}
    if include_nn:
        models["nn"] = _train_nn(train_rows, seed=seed)
    return models


def probability(models: dict, name: str, row: dict) -> float:
    if name == "dt":
        name = "tree"
    if name == "tree":
        return _tree_prob(models["tree"], row)
    if name == "nb":
        return _nb_prob(models["nb"], row)
    if name == "nn":
        return _nn_prob(models["nn"], row)
    raise ValueError(f"Unknown model {name!r}. Use dt, nb or nn.")


def train_and_evaluate(df: pd.DataFrame, seed: int = 7) -> pd.DataFrame:
    """Hold-out metrics for the three models. seed shuffles the split."""
    train, test = train_test_split(df, 0.8, seed)
    train_rows = _rows(train)
    test_rows = _rows(test)
    models = fit_models(train_rows)
    table = []
    names = [
        ("dt", "tree", "Decision tree"),
        ("nb", "nb", "Naive Bayes"),
        ("nn", "nn", "Neural network"),
    ]
    for key, internal, label in names:
        probs = [probability(models, internal, row) for row in test_rows]
        scores = _confusion(probs, test_rows)
        scores["model"] = label
        scores["key"] = key
        table.append(scores)
    on_time = sum(1 for row in test_rows if row["late"] == 0) / len(test_rows)
    table.append(
        {
            "model": "Majority class (always on time)",
            "key": "majority",
            "accuracy": on_time,
            "precision_late": 0.0,
            "recall_late": 0.0,
            "f1_late": 0.0,
            "tp": 0,
            "tn": sum(1 for row in test_rows if row["late"] == 0),
            "fp": 0,
            "fn": sum(1 for row in test_rows if row["late"] == 1),
        }
    )
    # Stash the fitted models on the frame's attrs so predict.py can save them
    # without training a second time. pandas keeps attrs across this return.
    result = pd.DataFrame(table)
    result.attrs["models"] = models
    result.attrs["train_rows"] = len(train_rows)
    result.attrs["test_rows"] = len(test_rows)
    return result


class _LateClassifier(BaseEstimator, ClassifierMixin):
    """sklearn-style wrapper around one of the three learners above."""

    def __init__(self, kind: str = "nn"):
        self.kind = kind

    def fit(self, X, y):
        frame = pd.DataFrame(X, columns=FEATURES).copy()
        frame["late"] = list(y)
        self.models_ = fit_models(_rows(frame))
        self.classes_ = [0, 1]
        return self

    def predict_proba(self, X):
        frame = pd.DataFrame(X, columns=FEATURES)
        rows = _rows(frame.assign(late=0))
        late = [probability(self.models_, self.kind, row) for row in rows]
        return [[1.0 - p, p] for p in late]

    def predict(self, X):
        return [1 if pair[1] >= 0.5 else 0 for pair in self.predict_proba(X)]


def build_model(name: Literal["dt", "nb", "nn"]) -> Pipeline:
    """A scikit-learn Pipeline with one of the three project classifiers."""
    if name not in {"dt", "nb", "nn"}:
        raise ValueError("name must be 'dt', 'nb' or 'nn'")
    return Pipeline([("model", _LateClassifier(kind=name))])

# ------------------------------------------------------------
# Owner: Hamim (Part 3 - Uncertainty, Learning, Utility, Game Search & Chat)
# File: modules/uncertainty/bayes.py - Bayes' rule for P(late) plus certainty factors
# ------------------------------------------------------------

"""M08. Bayes' rule for P(late | rain, rush hour), plus certainty factors.

We start from a prior P(late) and update it when we see evidence.
Assuming rain and rush hour are independent given late / on time
(the naive Bayes assumption):

  P(late | rain, rush) = P(rain|late) P(rush|late) P(late) / P(rain, rush)

The denominator adds the late case and the on-time case so the two
posteriors sum to 1. If one piece of evidence is unknown, leave it out.

Worked example (the defaults in data/bayes_params.json):
  rain and rush -> 0.126 / 0.168 = 0.75. The prior was 0.30.

Certainty factors (Shortliffe's MYCIN style) are a second, simpler way to
attach a confidence to a piece of advice and combine two of them.

Textbook: Russell and Norvig, AIMA, the probability chapter; Pearl 1988.
"""

from __future__ import annotations

import json

import pandas as pd

from modules.paths import resolve_path


def is_rush_hour(hour: float) -> bool:
    """Dhaka rush hours used everywhere in this project: 7-10 and 16-20."""
    return (7 <= hour <= 10) or (16 <= hour <= 20)


def load_params(path: str = "data/bayes_params.json") -> dict:
    file_path = resolve_path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Cannot find Bayes parameters: {path}")
    return json.loads(file_path.read_text(encoding="utf-8"))


def posterior_late(params: dict, rain: bool | None, rush: bool | None) -> dict:
    """Return the posterior and the intermediate numbers for the explanation panel.

    rain or rush may be None, which means that piece of evidence is unknown.
    """
    prior = float(params["late"])

    def likelihood(is_late: bool) -> tuple[float, list[float]]:
        parts: list[float] = []
        if rain is not None:
            if is_late:
                parts.append(params["rain_given_late"] if rain else 1.0 - params["rain_given_late"])
            else:
                parts.append(
                    params["rain_given_ontime"] if rain else 1.0 - params["rain_given_ontime"]
                )
        if rush is not None:
            if is_late:
                parts.append(params["rush_given_late"] if rush else 1.0 - params["rush_given_late"])
            else:
                parts.append(
                    params["rush_given_ontime"] if rush else 1.0 - params["rush_given_ontime"]
                )
        value = 1.0
        for part in parts:
            value *= part
        return value, parts

    late_likelihood, late_parts = likelihood(True)
    on_time_likelihood, on_time_parts = likelihood(False)
    late_term = prior * late_likelihood
    on_time_term = (1.0 - prior) * on_time_likelihood
    evidence = late_term + on_time_term
    posterior = late_term / evidence if evidence else 0.0
    return {
        "posterior": posterior,
        "numerator": late_term,
        "on_time_term": on_time_term,
        "evidence": evidence,
        "parts_late": late_parts,
        "parts_ontime": on_time_parts,
    }


def estimate_params(df: pd.DataFrame, alpha: float = 1.0) -> dict:
    """Estimate the five Bayes numbers from a deliveries table, with Laplace smoothing.

    `rain` is taken from a rain column if present, otherwise weather >= 1
    (rain or storm in the synthetic file).
    """
    frame = df.copy()
    if "rain" not in frame.columns:
        frame["rain"] = (frame["weather"] >= 1).astype(int)
    if "rush" not in frame.columns and "hour" in frame.columns:
        frame["rush"] = frame["hour"].map(lambda hour: int(is_rush_hour(hour)))
    late = frame["late"].astype(int) == 1
    on_time = ~late

    def smoothed(mask: pd.Series, column: str) -> float:
        subset = frame.loc[mask, column].astype(int)
        return (int((subset == 1).sum()) + alpha) / (len(subset) + 2 * alpha)

    n = len(frame)
    return {
        "late": (int(late.sum()) + alpha) / (n + 2 * alpha),
        "rain_given_late": smoothed(late, "rain"),
        "rain_given_ontime": smoothed(on_time, "rain"),
        "rush_given_late": smoothed(late, "rush"),
        "rush_given_ontime": smoothed(on_time, "rush"),
    }


def empirical_late_rate(df: pd.DataFrame, rain: bool, rush: bool) -> float:
    """Fraction of rows with this rain/rush pair that are actually late."""
    frame = df.copy()
    if "rain" not in frame.columns:
        frame["rain"] = (frame["weather"] >= 1).astype(int)
    if "rush" not in frame.columns and "hour" in frame.columns:
        frame["rush"] = frame["hour"].map(lambda hour: int(is_rush_hour(hour)))
    mask = (frame["rain"].astype(int) == int(rain)) & (frame["rush"].astype(int) == int(rush))
    subset = frame.loc[mask]
    if len(subset) == 0:
        return 0.0
    return float(subset["late"].astype(int).mean())


def cf_combine(a: float, b: float) -> float:
    """Combine two certainty factors in [-1, 1], MYCIN style."""
    if a >= 0 and b >= 0:
        return a + b * (1.0 - a)
    if a < 0 and b < 0:
        return a + b * (1.0 + a)
    return (a + b) / (1.0 - min(abs(a), abs(b)))

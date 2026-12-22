# ------------------------------------------------------------
# Owner: Hamim (Part 3 - Uncertainty, Learning, Utility, Game Search & Chat)
# File: modules/fuzzy/delay_fis.py - Mamdani fuzzy system for delay in minutes
# ------------------------------------------------------------

"""M09. Mamdani fuzzy system: traffic and time of day -> delay in minutes.

People say "traffic is medium" instead of "traffic is 47%". A fuzzy set lets
a number belong partly to several words. 40% traffic is 0.5 "medium" and
0 "low" with the sets in this project.

Steps (Mamdani and Assilian, 1975):
  1. Fuzzify: compute membership of the inputs in each set.
  2. Rule strength = min of the two input memberships (AND).
  3. Clip each output set at the strongest rule that points to it, then
     combine the clipped sets with max.
  4. Centroid: the centre of gravity of that shape, on a 0.1 minute grid.

The sets and the 3x3 rule table live in data/fuzzy_config.json so the
guide and the code stay on the same numbers.

scikit-fuzzy provides the same triangle and trapezoid formulas (trimf,
trapmf). The centroid below follows the prototype's 0.1-minute loop so the
worked example (traffic 40 at 08:00 -> about 36.7 min) matches the plan.
"""

from __future__ import annotations

import json

import numpy as np

from modules.paths import resolve_path


def tri(x: float, a: float, b: float, c: float) -> float:
    """Triangle membership. 0 outside [a, c], 1 at b."""
    if x <= a or x >= c:
        return 1.0 if x == b else 0.0
    if x <= b:
        return (x - a) / (b - a) if b != a else 1.0
    return (c - x) / (c - b) if c != b else 1.0


def trap(x: float, a: float, b: float, c: float, d: float) -> float:
    """Trapezoid membership. 1 between b and c, sloping shoulders, 0 outside."""
    if x < a or x > d:
        return 0.0
    if b <= x <= c:
        return 1.0
    if x < b:
        return 1.0 if b == a else (x - a) / (b - a)
    return 1.0 if d == c else (d - x) / (d - c)


def _piece(spec: dict, x: float) -> float:
    shape = spec["shape"]
    if shape == "tri":
        return tri(x, *spec["params"])
    if shape == "trap":
        return trap(x, *spec["params"])
    if shape == "max_tri":
        return max(tri(x, *params) for params in spec["params"])
    if shape == "max_trap":
        return max(trap(x, *params) for params in spec["params"])
    raise ValueError(f"Unknown membership shape: {shape}")


class DelayFIS:
    """Fuzzy delay estimator. estimate() returns minutes. explain() returns the working."""

    def __init__(self, config_path: str = "data/fuzzy_config.json") -> None:
        file_path = resolve_path(config_path)
        if not file_path.is_file():
            raise FileNotFoundError(f"Cannot find fuzzy config: {config_path}")
        self.config = json.loads(file_path.read_text(encoding="utf-8"))
        self.rules: list[tuple[str, str, str]] = [tuple(rule) for rule in self.config["rules"]]

    def _hour_membership(self, hour: float) -> dict[str, float]:
        specs = self.config["hour"]
        rush = _piece(specs["rush"], hour)
        night = _piece(specs["night"], hour)
        # normal fills whatever rush and night do not cover, and never goes negative.
        normal = max(0.0, 1.0 - rush - night)
        return {"rush": rush, "night": night, "normal": normal}

    def _traffic_membership(self, traffic: float) -> dict[str, float]:
        return {name: _piece(spec, traffic) for name, spec in self.config["traffic"].items()}

    def _delay_membership(self, name: str, minute: float) -> float:
        return _piece(self.config["delay"][name], minute)

    def explain(self, traffic: float, hour: float) -> dict:
        """Memberships, fired rules, clipped output and the centroid."""
        traffic = min(100.0, max(0.0, float(traffic)))
        hour = min(24.0, max(0.0, float(hour)))
        traffic_mu = self._traffic_membership(traffic)
        hour_mu = self._hour_membership(hour)
        fired = []
        clip = {name: 0.0 for name in self.config["delay"]}
        for traffic_set, hour_set, output_set in self.rules:
            strength = min(traffic_mu[traffic_set], hour_mu[hour_set])
            fired.append(
                {
                    "traffic": traffic_set,
                    "time": hour_set,
                    "out": output_set,
                    "strength": strength,
                }
            )
            clip[output_set] = max(clip[output_set], strength)

        numerator = 0.0
        denominator = 0.0
        step = 0.1
        minute = 0.0
        # Same 0.1 grid as the prototype: x = 0, 0.1, 0.2, ... 60.
        while minute <= 60.0 + 1e-9:
            height = max(min(clip[name], self._delay_membership(name, minute)) for name in clip)
            numerator += minute * height
            denominator += height
            minute += step
        delay = numerator / denominator if denominator else 0.0
        return {
            "traffic": traffic,
            "hour": hour,
            "traffic_membership": traffic_mu,
            "hour_membership": hour_mu,
            "fired": fired,
            "clip": clip,
            "delay": delay,
        }

    def estimate(self, traffic: float, hour: float) -> float:
        """Expected extra delay in minutes."""
        return self.explain(traffic, hour)["delay"]

    def surface(self, step: float = 5) -> np.ndarray:
        """Delay for a grid of traffic (rows) and hour (columns). Used for the heat map."""
        traffics = np.arange(0.0, 100.0 + 1e-9, step)
        hours = np.arange(0.0, 24.0, step)
        grid = np.zeros((len(traffics), len(hours)))
        for i, traffic in enumerate(traffics):
            for j, hour in enumerate(hours):
                grid[i, j] = self.estimate(float(traffic), float(hour))
        return grid

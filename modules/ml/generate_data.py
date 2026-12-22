# ------------------------------------------------------------
# Owner: Hamim (Part 3 - Uncertainty, Learning, Utility, Game Search & Chat)
# File: modules/ml/generate_data.py - Synthetic delivery dataset
# ------------------------------------------------------------

"""M10. Synthetic delivery dataset.

The label is made from a formula plus noise, with seed 2026, the same recipe
as the HTML prototype. A model can at best learn that formula. The rows are
not real Dhaka deliveries. The Streamlit app and the tests use the larger
file from simulate_history.py (about 1,200 rows). This function is the
original 300-row recipe, kept so the prototype comparison still runs.

    score = 0.15*distance + 0.03*traffic + 0.8*weather + 1.2*rush
            - 0.8*priority + Normal(0, 0.6^2)
    late  = 1 when score > 3.8

The random stream is mulberry32 (see modules/rng_util.py), not numpy's
Generator. numpy would draw different rows. Using the prototype's generator
makes the file and the accuracy numbers match the original 300-row recipe: 135 of 300
rows are late, and the test-set accuracies are 78.3% / 88.3% / 88.3%.
"""

from __future__ import annotations

from pathlib import Path

import math

import pandas as pd

from modules.rng_util import gauss, mulberry32, round1


def _js_round(value: float) -> int:
    """Math.round for a non-negative number (half goes up, not banker's rounding)."""
    return int(math.floor(value + 0.5))


from modules.uncertainty.bayes import is_rush_hour

COLUMNS = ["distance", "traffic", "weather", "hour", "rush", "priority", "late"]


def generate_deliveries(
    n: int = 300, seed: int = 2026, path: str | None = "data/deliveries.csv"
) -> pd.DataFrame:
    """Build n rows. Pass path=None to skip writing a file."""
    rng = mulberry32(seed)
    rows = []
    for _ in range(n):
        distance = round1(1 + rng() * 19)
        traffic = _js_round(rng() * 100)
        weather_draw = rng()
        if weather_draw < 0.6:
            weather = 0  # clear
        elif weather_draw < 0.9:
            weather = 1  # rain
        else:
            weather = 2  # storm
        hour = int(rng() * 24)
        priority = 1 if rng() < 0.3 else 0
        rush = 1 if is_rush_hour(hour) else 0
        score = (
            0.15 * distance
            + 0.03 * traffic
            + 0.8 * weather
            + 1.2 * rush
            - 0.8 * priority
            + 0.6 * gauss(rng)
        )
        rows.append(
            {
                "distance": distance,
                "traffic": traffic,
                "weather": weather,
                "hour": hour,
                "rush": rush,
                "priority": priority,
                "late": 1 if score > 3.8 else 0,
            }
        )
    frame = pd.DataFrame(rows, columns=COLUMNS)
    if path:
        destination = Path(path)
        if not destination.is_absolute():
            from modules.paths import project_root

            # Write next to the project when the caller uses the default relative path
            # and that folder exists; otherwise honour the relative path as given.
            candidate = Path(path)
            if not candidate.parent.exists():
                destination = project_root() / path
            else:
                destination = candidate
        destination.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(destination, index=False)
    return frame

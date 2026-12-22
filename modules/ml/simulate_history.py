# ------------------------------------------------------------
# Owner: Hamim (Part 3 - Uncertainty, Learning, Utility, Game Search & Chat)
# File: modules/ml/simulate_history.py - Larger synthetic delivery history
# ------------------------------------------------------------

"""A larger synthetic delivery history. These rows are not from a real company.

Each row is one made-up delivery in Dhaka:

- area is one of the 20 real areas, chosen uniformly
- distance is the shortest-road kilometres from Karwan Bazar to that area
  (the graph), so the number is a real route length, not a random 1–20
- hour is 0–23, rush follows the project's 7–10 and 16–20 rule
- traffic is 0–100, weather is clear / rain / storm (60% / 30% / 10%)
- vehicle is bike or car, priority is normal or high
- late is 1 when this score is above 3.6:

    0.10 * distance + 0.02 * traffic + 0.7 * weather + 1.0 * rush
    + 0.35 * (1 if bike else 0) - 0.6 * priority + Normal(0, 0.7^2)

The random stream is mulberry32 with the seed you pass (default 2026), so
the file can be rebuilt exactly. Say "synthetic" if you are asked where the
rows came from.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from modules.graph.map_graph import load_graph, shortest_distances
from modules.rng_util import gauss, mulberry32, round1
from modules.uncertainty.bayes import is_rush_hour

COLUMNS = [
    "distance",
    "traffic",
    "weather",
    "hour",
    "rush",
    "priority",
    "late",
    "area",
    "vehicle",
    "rain",
]


def simulate_history(
    n: int = 1200,
    seed: int = 2026,
    path: str | None = "data/deliveries.csv",
    depot: str = "Karwan Bazar",
) -> pd.DataFrame:
    """Build n synthetic deliveries. Pass path=None to skip writing the file."""
    graph = load_graph()
    distances = {area: round1(km) for area, km in shortest_distances(graph, depot).items()}
    areas = [area for area in distances if area != depot]
    rng = mulberry32(seed)
    rows = []
    for _ in range(n):
        area = areas[int(rng() * len(areas))]
        distance = distances[area]
        traffic = int(rng() * 101)  # 0..100, same rounding style as floor of rng*101
        if traffic > 100:
            traffic = 100
        draw = rng()
        weather = 0 if draw < 0.6 else 1 if draw < 0.9 else 2
        hour = int(rng() * 24)
        rush = 1 if is_rush_hour(hour) else 0
        priority = 1 if rng() < 0.3 else 0
        vehicle = "bike" if rng() < 0.65 else "car"
        bike = 1 if vehicle == "bike" else 0
        score = (
            0.10 * distance
            + 0.02 * traffic
            + 0.7 * weather
            + 1.0 * rush
            + 0.35 * bike
            - 0.6 * priority
            + 0.7 * gauss(rng)
        )
        rows.append(
            {
                "distance": distance,
                "traffic": traffic,
                "weather": weather,
                "hour": hour,
                "rush": rush,
                "priority": priority,
                "late": 1 if score > 3.6 else 0,
                "area": area,
                "vehicle": vehicle,
                "rain": 1 if weather >= 1 else 0,
            }
        )
    frame = pd.DataFrame(rows, columns=COLUMNS)
    if path:
        destination = Path(path)
        if not destination.is_absolute():
            from modules.paths import project_root

            if not destination.parent.exists():
                destination = project_root() / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(destination, index=False)
    return frame

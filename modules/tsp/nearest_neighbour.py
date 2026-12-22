# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: modules/tsp/nearest_neighbour.py - Nearest-neighbour TSP heuristic
# ------------------------------------------------------------

"""M04. Nearest-neighbour heuristic for the travelling salesperson problem.

Start at the depot. Repeatedly go to the closest stop that has not been
visited yet. If two stops are equally close, keep the one that appears
first in the stop list. Then return to the depot.

This is fast (about n squared steps) and can be clearly worse than the
best tour (Rosenkrantz, Stearns and Lewis, 1977).
"""

from __future__ import annotations

import time

from agent.models import Graph, TourResult
from modules.tsp.common import clean_stops, distance_matrix, empty_tour, expand_tour, tour_cost

# Re-exported so callers can write `from modules.tsp.nearest_neighbour import distance_matrix`.
__all__ = ["distance_matrix", "nearest_neighbour", "tour_cost"]


def nearest_neighbour(g: Graph, depot: str, stops: list[str]) -> TourResult:
    """Build one closed tour with the nearest-neighbour rule."""
    if depot not in g.adj:
        raise KeyError(f"Unknown area: {depot}")
    started = time.perf_counter()
    stops = clean_stops(depot, stops)
    for stop in stops:
        if stop not in g.adj:
            raise KeyError(f"Unknown area: {stop}")
    if not stops:
        return empty_tour(depot, "nearest neighbour", (time.perf_counter() - started) * 1000.0)

    matrix = distance_matrix(g, [depot, *stops])
    remaining = list(stops)
    current = depot
    order: list[str] = []
    while remaining:
        # Strict < keeps the earlier stop when distances are equal.
        best = remaining[0]
        for candidate in remaining[1:]:
            if matrix[current][candidate] < matrix[current][best] - 1e-9:
                best = candidate
        order.append(best)
        remaining.remove(best)
        current = best
    return TourResult(
        order=order,
        cost_km=tour_cost(matrix, depot, order),
        full_path=expand_tour(g, depot, order),
        runtime_ms=(time.perf_counter() - started) * 1000.0,
        method="nearest neighbour",
    )

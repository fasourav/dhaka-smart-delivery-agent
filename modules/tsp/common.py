# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: modules/tsp/common.py - Shared TSP helpers
# ------------------------------------------------------------

"""Shared TSP helpers: clean the stop list, distance matrix, tour cost, full road path."""

from __future__ import annotations

import warnings

from agent.models import Graph, TourResult
from modules.graph.map_graph import shortest_distances
from modules.rng_util import round1
from modules.search.informed import astar


def clean_stops(depot: str, stops: list[str]) -> list[str]:
    """Drop the depot if it was passed as a stop, and drop duplicates (keep first)."""
    cleaned: list[str] = []
    seen: set[str] = set()
    for stop in stops:
        if stop == depot:
            warnings.warn(f"Removed depot '{depot}' from the stop list.", stacklevel=2)
            continue
        if stop in seen:
            warnings.warn(f"Duplicate stop '{stop}' removed.", stacklevel=2)
            continue
        seen.add(stop)
        cleaned.append(stop)
    return cleaned


def distance_matrix(g: Graph, nodes: list[str]) -> dict[str, dict[str, float]]:
    """Shortest road km between every pair in nodes, rounded to 0.1 km.

    This is the 'metric closure': the TSP treats each pair of stops as one hop,
    but the hop cost is the real shortest path through the city.
    """
    matrix: dict[str, dict[str, float]] = {name: {} for name in nodes}
    for source in nodes:
        dist = shortest_distances(g, source)
        for target in nodes:
            matrix[source][target] = round1(dist[target])
    return matrix


def tour_cost(matrix: dict[str, dict[str, float]], depot: str, order: list[str]) -> float:
    """Closed tour cost: depot -> order[0] -> ... -> order[-1] -> depot."""
    if not order:
        return 0.0
    total = matrix[depot][order[0]]
    for left, right in zip(order, order[1:]):
        total += matrix[left][right]
    total += matrix[order[-1]][depot]
    return round1(total)


def expand_tour(g: Graph, depot: str, order: list[str]) -> list[str]:
    """Replace each hop by the A* road path, giving the full list of areas."""
    if not order:
        return [depot]
    sequence = [depot, *order, depot]
    full = [depot]
    for left, right in zip(sequence, sequence[1:]):
        if left == right:
            continue
        result = astar(g, left, right)
        if not result.found:
            raise ValueError(f"No road path from {left} to {right}")
        full.extend(result.path[1:])
    return full


def empty_tour(depot: str, method: str, runtime_ms: float) -> TourResult:
    return TourResult(
        order=[],
        cost_km=0.0,
        full_path=[depot],
        runtime_ms=runtime_ms,
        method=method,
        history=[],
    )

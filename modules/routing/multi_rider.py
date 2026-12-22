# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: modules/routing/multi_rider.py - One closed tour per assigned rider
# ------------------------------------------------------------

"""Split a solved schedule into one closed tour per rider.

The CSP has already decided who can take which order (vehicle, zone, capacity,
time window). This module only orders the stops that rider was given, using
brute force up to 8 stops and the genetic algorithm after that.

The depot is fixed at both ends of every tour. Two orders in the same area
for the same rider become one stop.
"""

from __future__ import annotations

from agent.models import Graph, Order, TourResult
from modules.tsp.brute_force import brute_force
from modules.tsp.common import empty_tour
from modules.tsp.ga import genetic_algorithm


def stops_for_riders(
    orders: list[Order],
    assignment: dict[str, tuple[str, int]] | None,
    depot: str,
) -> dict[str, list[str]]:
    """rider id -> stop names, in the order the orders were given."""
    grouped: dict[str, list[str]] = {}
    if not assignment:
        return grouped
    for order in orders:
        assigned = assignment.get(order.order_id)
        if assigned is None or order.area == depot:
            continue
        rider_id = assigned[0]
        bucket = grouped.setdefault(rider_id, [])
        if order.area not in bucket:
            bucket.append(order.area)
    return grouped


def build_rider_tours(
    graph: Graph,
    depot: str,
    orders: list[Order],
    assignment: dict[str, tuple[str, int]] | None,
    ga_cfg: dict | None = None,
) -> dict[str, TourResult]:
    """One TourResult per rider who has at least one stop."""
    ga_cfg = ga_cfg or {}
    tours: dict[str, TourResult] = {}
    for rider_id, stops in stops_for_riders(orders, assignment, depot).items():
        if not stops:
            tours[rider_id] = empty_tour(depot, "no stops", 0.0)
        elif len(stops) <= 8:
            tours[rider_id] = brute_force(graph, depot, stops)
        else:
            tours[rider_id] = genetic_algorithm(
                graph,
                depot,
                stops,
                pop_size=int(ga_cfg.get("pop_size", 60)),
                generations=int(ga_cfg.get("generations", 150)),
                mutation_rate=float(ga_cfg.get("mutation_rate", 0.05)),
                tournament_k=int(ga_cfg.get("tournament_k", 3)),
                elite=int(ga_cfg.get("elite", 2)),
                seed=int(ga_cfg.get("seed", 42)),
            )
    return tours


def total_km(tours: dict[str, TourResult]) -> float:
    from modules.rng_util import round1

    return round1(sum(tour.cost_km for tour in tours.values()))

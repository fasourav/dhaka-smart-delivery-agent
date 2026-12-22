# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: modules/search/informed.py - A* and Greedy Best-First search
# ------------------------------------------------------------

"""M03. Informed search: greedy best-first, A*, and hill climbing.

The heuristic h(n) is the straight-line distance from n to the goal.
It is admissible (never too high) and consistent (the triangle inequality
holds on every road), which is checked by check_admissible.

- Greedy best-first always expands the node that looks closest to the goal.
  It is fast and can miss the shortest road.
- A* expands the node with the smallest f(n) = g(n) + h(n), where g is the
  km already travelled. With this heuristic it returns the same route as UCS
  and usually expands fewer nodes (Hart, Nilsson and Raphael, 1968).
- Hill climbing only looks at the neighbours of the current area and steps
  to the one with the smallest h. It can get stuck. It is the local-search
  idea used here; the genetic algorithm in M04 is the project's
  main local-search method for multi-stop routes.

Textbook: Russell and Norvig, AIMA, informed search chapter.
"""

from __future__ import annotations

import math
import time

from agent.models import Graph, SearchResult
from modules.graph.map_graph import path_cost, shortest_distances, straight_km
from modules.search._engine import graph_search

Heuristic = callable


def greedy_best_first(
    g: Graph, start: str, goal: str, heuristic: Heuristic | None = None
) -> SearchResult:
    """Best-first search with f(n) = h(n). Not optimal."""
    return graph_search("greedy", g, start, goal, heuristic)


def astar(g: Graph, start: str, goal: str, heuristic: Heuristic | None = None) -> SearchResult:
    """A* with f(n) = g(n) + h(n). Optimal when h is admissible and consistent."""
    return graph_search("astar", g, start, goal, heuristic)


def hill_climbing(
    g: Graph, start: str, goal: str, heuristic: Heuristic | None = None
) -> SearchResult:
    """Steepest hill climbing on h. Lower h is better. May fail to find a path.

    From the current area, move to the neighbour with the smallest h, but
    only if that h is strictly better than where we are. Stop at a local
    minimum. The path may not visit the goal; then found is False.
    """
    if start not in g.adj:
        raise KeyError(f"Unknown area: {start}")
    if goal not in g.adj:
        raise KeyError(f"Unknown area: {goal}")
    h_of = heuristic or (lambda node, goal_name: straight_km(g, node, goal_name))
    started = time.perf_counter()
    path = [start]
    visited = {start}
    expanded = 0
    trace: list[dict] = []
    while path[-1] != goal:
        expanded += 1
        current = path[-1]
        trace.append({"node": current, "h": h_of(current, goal), "path": list(path)})
        candidates = [(name, km) for name, km in g.adj[current] if name not in visited]
        if not candidates:
            break
        # Name is the tie break so the result does not depend on dict order.
        best_name, _km = min(candidates, key=lambda item: (h_of(item[0], goal), item[0]))
        if best_name != goal and h_of(best_name, goal) >= h_of(current, goal) - 1e-9:
            trace.append({"node": best_name, "h": h_of(best_name, goal), "stuck": True})
            break
        path.append(best_name)
        visited.add(best_name)
        if len(path) > len(g.adj):
            break
    found = path[-1] == goal
    if found:
        trace.append({"node": goal, "h": 0.0, "path": list(path)})
    return SearchResult(
        path=path if found else [],
        cost_km=path_cost(g, path) if found else math.inf,
        expanded=expanded if not found else expanded + 1,
        generated=expanded,
        runtime_ms=(time.perf_counter() - started) * 1000.0,
        found=found,
        algorithm="Hill climbing",
        trace=trace,
    )


def check_admissible(g: Graph, heuristic: Heuristic | None = None) -> bool:
    """True when h(n, goal) <= true shortest distance for every pair of areas."""
    h_of = heuristic or (lambda node, goal_name: straight_km(g, node, goal_name))
    for goal in g.adj:
        dist = shortest_distances(g, goal)
        for node in g.adj:
            if h_of(node, goal) > dist[node] + 1e-6:
                return False
    return True


def zero_heuristic(_node: str, _goal: str) -> float:
    """h = 0. A* with this heuristic behaves like UCS."""
    return 0.0

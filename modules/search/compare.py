# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: modules/search/compare.py - Compare every search algorithm on one pair or the whole map
# ------------------------------------------------------------

"""Run every search on one pair of areas, or on every ordered pair.

The numbers are the same ones the single-algorithm pages show. A row is
optimal when its kilometres match UCS (the uninformed algorithm that
minimises distance).
"""

from __future__ import annotations

import math

from agent.models import Graph
from modules.search.informed import astar, greedy_best_first, hill_climbing
from modules.search.uninformed import bfs, dfs, ids, ucs

RUNNERS = (
    ("BFS", bfs),
    ("DFS", dfs),
    ("UCS", ucs),
    ("IDS", ids),
    ("Greedy", greedy_best_first),
    ("A*", astar),
    ("Hill climbing", hill_climbing),
)


def compare_pair(graph: Graph, start: str, goal: str) -> list[dict]:
    """One row per algorithm for this start and goal."""
    rows = []
    results = {}
    for name, function in RUNNERS:
        result = function(graph, start, goal)
        results[name] = result
        rows.append(
            {
                "start": start,
                "goal": goal,
                "algorithm": name,
                "km": None if not result.found else round(result.cost_km, 1),
                "expanded": result.expanded,
                "ms": round(result.runtime_ms, 3),
                "found": result.found,
            }
        )
    optimal = results["UCS"].cost_km if results["UCS"].found else None
    for row in rows:
        row["optimal"] = bool(
            row["found"] and optimal is not None and abs(row["km"] - optimal) < 0.05
        )
    return rows


def compare_all_pairs(graph: Graph) -> list[dict]:
    """Every ordered pair of distinct areas. 20 areas means 20×19 rows per algorithm."""
    names = list(graph.adj)
    rows: list[dict] = []
    for start in names:
        for goal in names:
            if start == goal:
                continue
            rows.extend(compare_pair(graph, start, goal))
    return rows


def summarise(rows: list[dict]) -> list[dict]:
    """Mean kilometres, expansions, and time, and how often each algorithm is optimal."""
    by_name: dict[str, list[dict]] = {}
    for row in rows:
        by_name.setdefault(row["algorithm"], []).append(row)
    summary = []
    for name, group in by_name.items():
        found = [row for row in group if row["found"] and row["km"] is not None]
        summary.append(
            {
                "algorithm": name,
                "pairs": len(group),
                "found": len(found),
                "mean_km": (
                    None if not found else round(sum(row["km"] for row in found) / len(found), 2)
                ),
                "mean_expanded": round(sum(row["expanded"] for row in group) / len(group), 2),
                "mean_ms": round(sum(row["ms"] for row in group) / len(group), 3),
                "optimal_rate": round(sum(1 for row in group if row["optimal"]) / len(group), 3),
            }
        )
    return summary


def finite_km(value) -> float:
    """Chart helper. A missing path is drawn as 0 so the axis stays numeric."""
    if value is None or (isinstance(value, float) and math.isinf(value)):
        return 0.0
    return float(value)

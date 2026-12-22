# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: modules/search/uninformed.py - Uninformed search: BFS, DFS, UCS, DLS and IDS
# ------------------------------------------------------------

"""M02. Uninformed search: BFS, DFS, UCS, DLS and IDS.

These algorithms do not know which way the goal is. They only see the roads.

- BFS expands the oldest node first. It finds the path with the fewest roads.
  That path is not always the shortest in kilometres.
- DFS expands the newest node first. It uses little memory but can wander.
- UCS (uniform-cost search, Dijkstra's algorithm) expands the cheapest path
  so far. With positive road km it finds the shortest route.
- DLS is DFS that refuses to go deeper than a limit.
- IDS repeats DLS with limit 0, then 1, then 2, ... It finds the fewest roads
  and only needs memory proportional to the depth (Korf, 1985).

Textbook: Russell and Norvig, AIMA, uninformed search chapter.
"""

from __future__ import annotations

import math
import time

from agent.models import Graph, SearchResult
from modules.graph.map_graph import path_cost
from modules.search._engine import depth_limited, graph_search


def bfs(g: Graph, start: str, goal: str) -> SearchResult:
    """Breadth-first search. Fewest roads, not necessarily fewest kilometres."""
    return graph_search("bfs", g, start, goal)


def dfs(g: Graph, start: str, goal: str) -> SearchResult:
    """Depth-first search. Fast to try, not optimal."""
    return graph_search("dfs", g, start, goal)


def ucs(g: Graph, start: str, goal: str) -> SearchResult:
    """Uniform-cost search. Optimal for positive edge weights."""
    return graph_search("ucs", g, start, goal)


def dls(g: Graph, start: str, goal: str, limit: int) -> SearchResult:
    """Depth-limited search. Fails (found=False) if the goal is deeper than limit."""
    if limit < 0:
        raise ValueError("limit must be >= 0")
    started = time.perf_counter()
    path, expanded, generated, _cutoff, trace = depth_limited(g, start, goal, limit)
    if path:
        return SearchResult(
            path=path,
            cost_km=path_cost(g, path),
            expanded=expanded + 1,
            generated=generated,
            runtime_ms=(time.perf_counter() - started) * 1000.0,
            found=True,
            algorithm="DLS",
            trace=trace,
        )
    return SearchResult(
        path=[],
        cost_km=math.inf,
        expanded=expanded,
        generated=generated,
        runtime_ms=(time.perf_counter() - started) * 1000.0,
        found=False,
        algorithm="DLS",
        trace=trace,
    )


def ids(g: Graph, start: str, goal: str, max_depth: int | None = None) -> SearchResult:
    """Iterative deepening. Optimal in number of roads. Stops by max_depth.

    max_depth is the deepest limit that will be tried. The default is
    len(nodes) - 1, which is enough for any simple path. If the goal is
    unreachable, the search stops instead of looping forever.
    """
    if start not in g.adj:
        raise KeyError(f"Unknown area: {start}")
    if goal not in g.adj:
        raise KeyError(f"Unknown area: {goal}")
    if max_depth is None:
        max_depth = len(g.adj) - 1

    started = time.perf_counter()
    expanded = 0
    generated = 1
    trace: list[dict] = []
    for limit in range(0, max_depth + 1):
        path, expanded, generated, cutoff, one_trace = depth_limited(
            g, start, goal, limit, count_offset=(expanded, generated)
        )
        trace.extend(one_trace)
        if path:
            return SearchResult(
                path=path,
                cost_km=path_cost(g, path),
                expanded=expanded + 1,
                generated=generated,
                runtime_ms=(time.perf_counter() - started) * 1000.0,
                found=True,
                algorithm="IDS",
                trace=trace,
            )
        if not cutoff:
            break
    return SearchResult(
        path=[],
        cost_km=math.inf,
        expanded=expanded,
        generated=generated,
        runtime_ms=(time.perf_counter() - started) * 1000.0,
        found=False,
        algorithm="IDS",
        trace=trace,
    )


# Public names used by the UI and the experiments.
SEARCHERS = {"BFS": bfs, "DFS": dfs, "UCS": ucs, "IDS": ids}

# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: modules/search/_engine.py - Shared graph-search loop for BFS, DFS, UCS, Greedy and A*
# ------------------------------------------------------------

"""One graph-search loop shared by BFS, DFS, UCS, Greedy and A*.

The differences are only:
- which node is taken out of the frontier next, and
- the number stored as the priority f.

Counting rule (same as the HTML mockup): a node is
"expanded" when it is taken off the frontier and goal-tested. A stale queue
entry (an old, worse path to a node we already handled) is skipped and not
counted. Ties in a priority queue are broken by insertion order. Neighbours
are visited in name order.

This is graph search, not tree search: we remember the best cost so far.
"""

from __future__ import annotations

import math
import time

from agent.models import Graph, SearchResult
from modules.graph.map_graph import path_cost, straight_km
from modules.rng_util import round1

Heuristic = callable  # (node, goal) -> float


def graph_search(
    algo: str,
    g: Graph,
    start: str,
    goal: str,
    heuristic: Heuristic | None = None,
) -> SearchResult:
    """Run BFS, DFS, UCS, Greedy or A* from start to goal."""
    _check_nodes(g, start, goal)
    if algo == "ids":
        raise ValueError("IDS has its own function because it repeats depth-limited search")

    started = time.perf_counter()
    h_of = heuristic or (lambda node, goal_name: straight_km(g, node, goal_name))
    use_priority = algo in {"ucs", "greedy", "astar"}

    def priority_of(node: str, cost_so_far: float) -> float:
        if algo == "ucs":
            return cost_so_far
        if algo == "greedy":
            return h_of(node, goal)
        if algo == "astar":
            return cost_so_far + h_of(node, goal)
        return 0.0

    # Each frontier item: node, g (km so far), f (priority), ord (tie break), p (parent).
    frontier: list[dict] = [
        {
            "n": start,
            "g": 0.0,
            "f": priority_of(start, 0.0) if use_priority else 0.0,
            "ord": 0,
        }
    ]
    parent: dict[str, str | None] = {start: None}
    best = {start: 0.0}
    explored: set[str] = set()
    trace: list[dict] = []
    order = 1
    expanded = 0
    generated = 1

    while frontier:
        index = 0
        if use_priority:
            for i in range(1, len(frontier)):
                candidate, chosen = frontier[i], frontier[index]
                better_f = candidate["f"] < chosen["f"] - 1e-9
                tie = abs(candidate["f"] - chosen["f"]) < 1e-9 and candidate["ord"] < chosen["ord"]
                if better_f or tie:
                    index = i
        elif algo == "dfs":
            index = len(frontier) - 1  # stack: newest item

        current = frontier.pop(index)
        node = current["n"]
        # Old queue entries for a node we already finished, or a worse g.
        if node in explored:
            continue
        if use_priority and current["g"] > best.get(node, math.inf) + 1e-9:
            continue
        if "p" in current:
            parent[node] = current["p"]

        trace.append(
            {
                "node": node,
                "g": round1(current["g"]),
                "f": round1(current["f"]),
                "h": round1(h_of(node, goal)) if algo in {"greedy", "astar"} else None,
                "frontier": [
                    {"n": item["n"], "g": round1(item["g"]), "f": round1(item["f"])}
                    for item in frontier
                ],
                "explored": sorted(explored),
            }
        )
        if node == goal:
            path = _reconstruct(parent, goal)
            return _result(
                algo, path, path_cost(g, path), expanded + 1, generated, started, True, trace
            )

        explored.add(node)
        expanded += 1
        # DFS pushes in reverse name order so the alphabetically first neighbour
        # sits on top of the stack and is expanded first.
        nbrs = list(reversed(g.adj[node])) if algo == "dfs" else g.adj[node]
        for neighbour, km in nbrs:
            if neighbour in explored:
                continue
            new_g = current["g"] + km
            if use_priority:
                if neighbour in best and best[neighbour] <= new_g + 1e-9:
                    continue
                best[neighbour] = new_g
                frontier.append(
                    {
                        "n": neighbour,
                        "g": new_g,
                        "f": priority_of(neighbour, new_g),
                        "ord": order,
                        "p": node,
                    }
                )
                order += 1
                generated += 1
            elif algo == "dfs":
                frontier = [item for item in frontier if item["n"] != neighbour]
                frontier.append({"n": neighbour, "g": new_g, "f": 0.0, "ord": order, "p": node})
                order += 1
                generated += 1
            elif not any(item["n"] == neighbour for item in frontier):
                frontier.append({"n": neighbour, "g": new_g, "f": 0.0, "ord": order, "p": node})
                order += 1
                generated += 1

    return _result(algo, [], math.inf, expanded, generated, started, False, trace)


def _check_nodes(g: Graph, start: str, goal: str) -> None:
    if start not in g.adj:
        raise KeyError(f"Unknown area: {start}")
    if goal not in g.adj:
        raise KeyError(f"Unknown area: {goal}")


def _reconstruct(parent: dict[str, str | None], node: str) -> list[str]:
    path = [node]
    while parent.get(path[0]) is not None:
        path.insert(0, parent[path[0]])
    return path


def _result(
    algo: str,
    path: list[str],
    cost: float,
    expanded: int,
    generated: int,
    started: float,
    found: bool,
    trace: list[dict],
) -> SearchResult:
    labels = {
        "bfs": "BFS",
        "dfs": "DFS",
        "ucs": "UCS",
        "greedy": "Greedy",
        "astar": "A*",
        "ids": "IDS",
        "dls": "DLS",
        "hill": "Hill climbing",
    }
    return SearchResult(
        path=path,
        cost_km=cost,
        expanded=expanded,
        generated=generated,
        runtime_ms=(time.perf_counter() - started) * 1000.0,
        found=found,
        algorithm=labels.get(algo, algo),
        trace=trace,
    )


def depth_limited(
    g: Graph,
    start: str,
    goal: str,
    limit: int,
    count_offset: tuple[int, int] = (0, 1),
) -> tuple[list[str] | None, int, int, bool, list[dict]]:
    """Depth-limited DFS used by DLS and by each round of IDS.

    Returns path or None, expanded, generated, cutoff?, trace.
    A node at exactly `limit` is goal-tested but not expanded, unless it is the goal.
    The goal itself is counted by the caller (expanded + 1), matching the prototype.
    """
    _check_nodes(g, start, goal)
    expanded, generated = count_offset
    trace: list[dict] = []
    cutoff = False

    def dive(path: list[str], depth: int) -> list[str] | None:
        nonlocal expanded, generated, cutoff
        node = path[-1]
        trace.append(
            {
                "node": node,
                "g": path_cost(g, path),
                "f": 0.0,
                "h": None,
                "limit": limit,
                "depth": depth,
                "frontier": [],
                "explored": path[:-1],
            }
        )
        if node == goal:
            return list(path)
        if depth == limit:
            cutoff = True
            return None
        expanded += 1
        for neighbour, _km in g.adj[node]:
            if neighbour in path:
                continue  # do not walk in a circle on this path
            generated += 1
            path.append(neighbour)
            found = dive(path, depth + 1)
            path.pop()
            if found:
                return found
        return None

    found_path = dive([start], 0)
    return found_path, expanded, generated, cutoff, trace

# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: modules/graph/map_graph.py - Dhaka area graph and straight-line heuristic
# ------------------------------------------------------------

"""M01. Dhaka area graph and the straight-line heuristic.

Textbook idea: a search problem needs states, actions and a step cost.
Here a state is an area, an action is a road, and the cost is kilometres.

The straight-line distance is the heuristic h(n) for Greedy search and A*.
Because every road is at least as long as the straight line, h never
overestimates, so A* is optimal (Hart, Nilsson and Raphael, 1968).
"""

from __future__ import annotations

import csv
import math

import networkx as nx

from agent.models import Graph
from modules.paths import resolve_path


def zone_from_y(y_km: float) -> str:
    """North / Central / South from the planning y coordinate."""
    if y_km < 11:
        return "North"
    if y_km < 16:
        return "Central"
    return "South"


def load_graph(areas_csv: str = "data/areas.csv", roads_csv: str = "data/roads.csv") -> Graph:
    """Read the CSVs and build an undirected graph.

    Neighbours are sorted by name so every search algorithm is deterministic.
    """
    areas_path = resolve_path(areas_csv)
    roads_path = resolve_path(roads_csv)
    if not areas_path.is_file():
        raise FileNotFoundError(f"Cannot find areas file: {areas_csv}")
    if not roads_path.is_file():
        raise FileNotFoundError(f"Cannot find roads file: {roads_csv}")

    pos: dict[str, tuple[float, float]] = {}
    zone: dict[str, str] = {}
    latlon: dict[str, tuple[float, float]] = {}
    with areas_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            name = row["name"].strip()
            if name in pos:
                raise ValueError(f"Duplicate area name: {name}")
            pos[name] = (float(row["x_km"]), float(row["y_km"]))
            zone[name] = row["zone"].strip()
            if row.get("lat") and row.get("lon"):
                latlon[name] = (float(row["lat"]), float(row["lon"]))

    adj: dict[str, list[tuple[str, float]]] = {name: [] for name in pos}
    seen: set[tuple[str, str]] = set()
    with roads_path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            start, end = row["from"].strip(), row["to"].strip()
            km = float(row["km"])
            if start not in pos or end not in pos:
                raise ValueError(f"Road {start} -> {end} uses an unknown area")
            if start == end:
                raise ValueError(f"Self-loop is not allowed: {start}")
            if km <= 0:
                raise ValueError(f"Road {start} -> {end} must have km > 0")
            key = tuple(sorted((start, end)))
            if key in seen:
                raise ValueError(f"Duplicate road: {start} -> {end}")
            seen.add(key)
            adj[start].append((end, km))
            adj[end].append((start, km))

    for name in adj:
        adj[name].sort(key=lambda item: item[0])
    return Graph(adj=adj, pos=pos, zone=zone, latlon=latlon)  # type: ignore[arg-type]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in kilometres. This is the straight-line heuristic."""
    radius = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lon = math.radians(lon2 - lon1)
    h = math.sin(d_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(d_lon / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(h))


def straight_km(g: Graph, a: str, b: str) -> float:
    """Straight-line km. Uses real lat/lon when the graph has them, else the planning x/y."""
    if a not in g.pos and a not in g.latlon:
        raise KeyError(f"Unknown area: {a}")
    if b not in g.pos and b not in g.latlon:
        raise KeyError(f"Unknown area: {b}")
    if g.latlon and a in g.latlon and b in g.latlon:
        lat1, lon1 = g.latlon[a]
        lat2, lon2 = g.latlon[b]
        return haversine_km(lat1, lon1, lat2, lon2)
    ax, ay = g.pos[a]
    bx, by = g.pos[b]
    return math.hypot(ax - bx, ay - by)


def neighbors(g: Graph, node: str) -> list[tuple[str, float]]:
    """Neighbours of node as (name, km), already sorted by name."""
    if node not in g.adj:
        raise KeyError(f"Unknown area: {node}")
    return list(g.adj[node])


def path_cost(g: Graph, path: list[str]) -> float:
    """Sum of road km along a path, rounded to 0.1 like the prototype."""
    from modules.rng_util import round1

    if len(path) <= 1:
        return 0.0
    total = 0.0
    for left, right in zip(path, path[1:]):
        total += _edge_km(g, left, right)
    return round1(total)


def _edge_km(g: Graph, a: str, b: str) -> float:
    if a not in g.adj:
        raise KeyError(f"Unknown area: {a}")
    for neighbour, km in g.adj[a]:
        if neighbour == b:
            return km
    raise ValueError(f"No road between {a} and {b}")


def to_networkx(g: Graph) -> nx.Graph:
    """Undirected NetworkX graph. Edge attribute `weight` is the road km."""
    graph = nx.Graph()
    for name, (x_km, y_km) in g.pos.items():
        graph.add_node(name, x_km=x_km, y_km=y_km, zone=g.zone[name])
    for start, nbrs in g.adj.items():
        for end, km in nbrs:
            if start < end:
                graph.add_edge(start, end, weight=km)
    return graph


def validate_graph(g: Graph) -> list[str]:
    """Return a list of problems. An empty list means the graph is OK to search."""
    problems: list[str] = []
    seen: set[tuple[str, str]] = set()
    for start, nbrs in g.adj.items():
        names = [name for name, _km in nbrs]
        if names != sorted(names):
            problems.append(f"Neighbours of {start} are not sorted by name")
        if len(names) != len(set(names)):
            problems.append(f"Duplicate neighbour listed at {start}")
        for end, km in nbrs:
            if start == end:
                problems.append(f"Self-loop at {start}")
            if km <= 0:
                problems.append(f"Non-positive distance on {start} -> {end}")
            straight = straight_km(g, start, end)
            if km + 1e-6 < straight:
                problems.append(
                    f"Road {start} -> {end} is shorter than the straight line "
                    f"({km} < {straight:.2f}). A* would not be admissible."
                )
            key = tuple(sorted((start, end)))
            if start < end:
                if key in seen:
                    problems.append(f"Duplicate road {start} -- {end}")
                seen.add(key)
        expect = zone_from_y(g.pos[start][1])
        if g.zone.get(start) != expect:
            problems.append(
                f"Zone of {start} is {g.zone.get(start)} but y={g.pos[start][1]} means {expect}"
            )

    if g.adj:
        start = next(iter(g.adj))
        seen_nodes = _reachable(g, start)
        if len(seen_nodes) != len(g.adj):
            missing = sorted(set(g.adj) - seen_nodes)
            problems.append("Graph is not connected. Unreachable: " + ", ".join(missing))
    return problems


def _reachable(g: Graph, start: str) -> set[str]:
    seen: set[str] = set()
    stack = [start]
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        for neighbour, _km in g.adj[node]:
            stack.append(neighbour)
    return seen


def shortest_distances(g: Graph, source: str) -> dict[str, float]:
    """Dijkstra distances from source. Unreachable nodes stay at infinity.

    This is the reference used to build the TSP distance matrix. UCS in
    modules/search/uninformed.py is the same algorithm with a step trace.
    """
    if source not in g.adj:
        raise KeyError(f"Unknown area: {source}")
    dist = {name: math.inf for name in g.adj}
    dist[source] = 0.0
    done: set[str] = set()
    while len(done) < len(g.adj):
        pending = [name for name in g.adj if name not in done]
        if not pending:
            break
        current = min(pending, key=lambda name: dist[name])
        if dist[current] == math.inf:
            break
        done.add(current)
        for neighbour, km in g.adj[current]:
            updated = dist[current] + km
            if updated < dist[neighbour] - 1e-9:
                dist[neighbour] = updated
    return dist

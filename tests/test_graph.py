# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_graph.py - Map graph test cases
# ------------------------------------------------------------

"""M01 test cases for the area graph."""

import math

import networkx as nx
import pytest

from modules.graph.map_graph import (
    load_graph,
    neighbors,
    path_cost,
    shortest_distances,
    straight_km,
    to_networkx,
    validate_graph,
    zone_from_y,
)


def test_load_counts_and_validation(graph):
    assert len(graph.adj) == 20
    roads = sum(len(nbrs) for nbrs in graph.adj.values()) // 2
    assert roads == 34
    assert validate_graph(graph) == []


def test_straight_line_examples(graph):
    # Haversine between the real landmarks, not the old planning x/y grid.
    assert straight_km(graph, "Mohammadpur", "Bashundhara") == pytest.approx(8.57, abs=0.05)
    assert straight_km(graph, "Mirpur 10", "Mirpur 10") == 0.0
    assert graph.latlon["Karwan Bazar"][0] == pytest.approx(23.7516, abs=1e-4)


def test_path_cost_of_the_optimal_route(graph):
    path = [
        "Mohammadpur",
        "Mirpur 10",
        "Banani",
        "Gulshan 2",
        "Bashundhara",
    ]
    assert path_cost(graph, path) == pytest.approx(18.5, abs=1e-9)


def test_zones(graph):
    assert graph.zone["Uttara"] == "North"
    assert graph.zone["Tejgaon"] == "Central"
    assert graph.zone["Motijheel"] == "South"
    assert zone_from_y(10) == "North"
    assert zone_from_y(11) == "Central"
    assert zone_from_y(16) == "South"


def test_neighbours_are_sorted_and_unknown_raises(graph):
    names = [name for name, _km in neighbors(graph, "Airport")]
    assert names == sorted(names)
    with pytest.raises(KeyError):
        neighbors(graph, "Nowhere")


def test_missing_edge_raises(graph):
    with pytest.raises(ValueError):
        path_cost(graph, ["Uttara", "Old Dhaka"])


def test_admissible_and_consistent_for_every_pair(graph):
    """h(n, goal) <= shortest path, for all 400 pairs, and consistent on every road."""
    areas = list(graph.adj)
    assert len(areas) * len(areas) == 400
    for goal in areas:
        dist = shortest_distances(graph, goal)
        for node in areas:
            assert straight_km(graph, node, goal) <= dist[node] + 1e-6
    for start, nbrs in graph.adj.items():
        for end, km in nbrs:
            for goal in areas:
                assert straight_km(graph, start, goal) <= km + straight_km(graph, end, goal) + 1e-6


def test_networkx_matches_our_dijkstra(graph):
    built = to_networkx(graph)
    for source in graph.adj:
        dist = shortest_distances(graph, source)
        for target in graph.adj:
            if source == target:
                continue
            assert dist[target] == pytest.approx(
                nx.dijkstra_path_length(built, source, target, weight="weight"), abs=1e-6
            )


def test_bad_road_is_reported():
    graph = load_graph()
    # Pretend one road is impossibly short. validate_graph must notice.
    graph.adj["Uttara"] = [("Airport", 0.1)]
    graph.adj["Airport"] = [("Uttara", 0.1)] + [
        item for item in graph.adj["Airport"] if item[0] != "Uttara"
    ]
    problems = validate_graph(graph)
    assert any("shorter than the straight line" in problem for problem in problems)
    assert math.isfinite(straight_km(graph, "Uttara", "Airport"))

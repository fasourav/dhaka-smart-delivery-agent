# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_search.py - Search test cases
# ------------------------------------------------------------

"""M02 and M03. Mohammadpur -> Bashundhara is the demo pair."""

import math

import networkx as nx
import pytest

from modules.graph.map_graph import path_cost, to_networkx
from modules.search.informed import (
    astar,
    check_admissible,
    greedy_best_first,
    hill_climbing,
    zero_heuristic,
)
from modules.search.uninformed import bfs, dfs, dls, ids, ucs

START, GOAL = "Mohammadpur", "Bashundhara"
OPTIMAL = [
    "Mohammadpur",
    "Mirpur 10",
    "Banani",
    "Gulshan 2",
    "Bashundhara",
]
VIA_AIRPORT = ["Mohammadpur", "Mirpur 10", "Airport", "Bashundhara"]
DFS_PATH = [
    "Mohammadpur",
    "Dhanmondi",
    "Karwan Bazar",
    "Farmgate",
    "Mirpur 10",
    "Airport",
    "Banani",
    "Gulshan 2",
    "Bashundhara",
]


def test_uninformed_demo_pair(graph):
    cases = [
        (bfs, VIA_AIRPORT, 26.1, 14),
        (dfs, DFS_PATH, 37.5, 9),
        (ucs, OPTIMAL, 18.5, 19),
        (ids, VIA_AIRPORT, 26.1, 17),
    ]
    for function, path, cost, expanded in cases:
        result = function(graph, START, GOAL)
        assert result.found
        assert result.path == path
        assert result.cost_km == pytest.approx(cost, abs=1e-9)
        assert result.expanded == expanded
        assert result.cost_km == pytest.approx(path_cost(graph, result.path), abs=1e-9)


def test_informed_demo_pair(graph):
    greedy = greedy_best_first(graph, START, GOAL)
    star = astar(graph, START, GOAL)
    # With the OSRM roads this pair no longer fools greedy: it matches A*.
    assert greedy.path == OPTIMAL
    assert greedy.cost_km == pytest.approx(18.5, abs=1e-9)
    assert greedy.expanded == 5
    assert star.path == OPTIMAL
    assert star.cost_km == pytest.approx(18.5, abs=1e-9)
    assert star.expanded == 10
    assert [step["node"] for step in star.trace] == [
        "Mohammadpur",
        "Farmgate",
        "Dhanmondi",
        "Mirpur 10",
        "Karwan Bazar",
        "Tejgaon",
        "Banani",
        "Shahbag",
        "Gulshan 2",
        "Bashundhara",
    ]


def test_bfs_uses_fewer_roads_but_more_km(graph):
    breadth = bfs(graph, START, GOAL)
    optimal = ucs(graph, START, GOAL)
    assert len(breadth.path) - 1 == 3
    assert breadth.cost_km == pytest.approx(optimal.cost_km + 7.6, abs=1e-9)


def test_ucs_matches_networkx_on_every_ordered_pair(graph):
    built = to_networkx(graph)
    areas = list(graph.adj)
    checked = 0
    for source in areas:
        for target in areas:
            if source == target:
                continue
            result = ucs(graph, source, target)
            oracle = nx.dijkstra_path_length(built, source, target, weight="weight")
            assert result.found
            assert result.cost_km == pytest.approx(oracle, abs=0.051)
            checked += 1
    assert checked == 380


def test_astar_cost_matches_ucs_on_every_pair(graph):
    areas = list(graph.adj)
    for source in areas:
        for target in areas:
            if source == target:
                continue
            assert astar(graph, source, target).cost_km == pytest.approx(
                ucs(graph, source, target).cost_km, abs=1e-9
            )


def test_start_is_goal_and_unknown_and_unreachable(graph):
    result = bfs(graph, "Uttara", "Uttara")
    assert result.path == ["Uttara"]
    assert result.cost_km == 0
    assert result.expanded == 1
    with pytest.raises(KeyError):
        dfs(graph, "Uttara", "Not a place")
    broken = graph
    # A copy would be safer; mutate a throwaway graph built the same way.
    from modules.graph.map_graph import load_graph

    lonely = load_graph()
    lonely.adj["Uttara"] = []
    missed = bfs(lonely, "Uttara", "Old Dhaka")
    assert missed.found is False
    assert missed.path == []
    assert missed.cost_km == math.inf


def test_ids_stops_at_max_depth(graph):
    # The goal is 3 roads away, so a limit of 2 must fail and 3 must succeed.
    assert dls(graph, START, GOAL, limit=2).found is False
    limited = dls(graph, START, GOAL, limit=3)
    assert limited.found
    assert limited.path == VIA_AIRPORT
    shallow = ids(graph, START, GOAL, max_depth=2)
    assert shallow.found is False
    deep = ids(graph, START, GOAL, max_depth=3)
    assert deep.path == VIA_AIRPORT


def test_zero_heuristic_matches_ucs_cost(graph):
    star = astar(graph, START, GOAL, heuristic=zero_heuristic)
    optimal = ucs(graph, START, GOAL)
    assert star.path == optimal.path
    assert star.cost_km == optimal.cost_km


def test_heuristic_is_admissible(graph):
    assert check_admissible(graph) is True


def test_hill_climbing_on_the_demo_pair(graph):
    # On this pair the neighbour with the smallest straight-line distance
    # happens to be the same first step as greedy, and the walk does reach the goal.
    result = hill_climbing(graph, START, GOAL)
    assert result.found
    assert result.path == OPTIMAL
    assert result.cost_km == pytest.approx(18.5, abs=1e-9)
    assert result.algorithm == "Hill climbing"

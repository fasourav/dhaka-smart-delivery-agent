# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_tsp.py - TSP test cases
# ------------------------------------------------------------

"""M04. The 6 dashboard stops, depot Karwan Bazar."""

import random

import pytest

from modules.tsp.brute_force import brute_force
from modules.tsp.ga import genetic_algorithm, order_crossover, swap_mutation
from modules.tsp.nearest_neighbour import nearest_neighbour

STOPS = ["Gulshan 1", "Uttara", "Dhanmondi", "Old Dhaka", "Mirpur 10", "Bashundhara"]
DEPOT = "Karwan Bazar"
OPT = ["Dhanmondi", "Old Dhaka", "Gulshan 1", "Bashundhara", "Uttara", "Mirpur 10"]
NN = ["Dhanmondi", "Old Dhaka", "Gulshan 1", "Bashundhara", "Mirpur 10", "Uttara"]


def test_brute_force_and_nearest_neighbour(graph):
    exact = brute_force(graph, DEPOT, STOPS)
    heuristic = nearest_neighbour(graph, DEPOT, STOPS)
    assert exact.cost_km == pytest.approx(74.2, abs=1e-9)
    assert exact.order == OPT or exact.order == list(reversed(OPT))
    assert heuristic.cost_km == pytest.approx(86.4, abs=1e-9)
    assert heuristic.order == NN
    assert set(exact.order) == set(STOPS)
    assert exact.full_path[0] == DEPOT and exact.full_path[-1] == DEPOT


def test_ga_reaches_optimum_and_history_does_not_rise(graph):
    result = genetic_algorithm(graph, DEPOT, STOPS, seed=42)
    assert result.cost_km == pytest.approx(74.2, abs=1e-9)
    assert result.cost_km >= 74.2 - 1e-9
    assert set(result.order) == set(STOPS)
    assert result.history[0] >= result.history[-1]
    assert all(right <= left + 1e-9 for left, right in zip(result.history, result.history[1:]))
    # The prototype reaches the optimum by generation 3.
    assert result.history[3] == pytest.approx(74.2, abs=1e-9)


def test_order_crossover_example_and_property():
    class Fake:
        def __init__(self):
            self.values = iter([0.25, 0.5])

        def random(self):
            return next(self.values)

    child = order_crossover([1, 2, 3, 4, 5, 6, 7, 8], [8, 6, 4, 2, 7, 5, 3, 1], Fake())
    assert child == [2, 7, 3, 4, 5, 1, 8, 6]
    rng = random.Random(0)
    for _ in range(200):
        parent1 = list(range(8))
        parent2 = list(range(8))
        rng.shuffle(parent1)
        rng.shuffle(parent2)
        kid = order_crossover(parent1, parent2, rng)
        assert sorted(kid) == list(range(8))


def test_swap_mutation_keeps_a_permutation():
    rng = random.Random(1)
    mutated = swap_mutation([2, 7, 3, 4, 5, 1, 8, 6], 1.0, rng)
    assert sorted(mutated) == [1, 2, 3, 4, 5, 6, 7, 8]


def test_edge_cases(graph):
    empty = nearest_neighbour(graph, DEPOT, [])
    assert empty.order == [] and empty.cost_km == 0
    one = brute_force(graph, DEPOT, ["Dhanmondi"])
    assert one.order == ["Dhanmondi"]
    assert one.cost_km > 0
    with pytest.raises(ValueError):
        brute_force(graph, DEPOT, [f"s{i}" for i in range(9)])
    with pytest.raises(ValueError):
        genetic_algorithm(graph, DEPOT, STOPS, pop_size=2, tournament_k=3)


def test_duplicate_and_depot_stops_are_removed(graph):
    with pytest.warns(UserWarning):
        result = nearest_neighbour(graph, DEPOT, ["Dhanmondi", "Dhanmondi", DEPOT])
    assert result.order == ["Dhanmondi"]

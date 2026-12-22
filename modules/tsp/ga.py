# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: modules/tsp/ga.py - Genetic algorithm for the TSP
# ------------------------------------------------------------

"""M04. Genetic algorithm for the TSP (Holland 1975, order crossover from Davis 1985).

A chromosome is one order of the stops. The depot stays fixed at both ends.
Fitness is 1 / tour length, so a shorter tour is fitter. We do not store
fitness explicitly: we just keep the tour with the smallest km.

Steps each generation:
1. Elitism: copy the best `elite` tours unchanged.
2. Tournament selection: pick k tours at random, keep the shortest.
3. Order crossover (OX): copy a slice from parent 1, fill the rest from parent 2.
4. Swap mutation: each position is swapped with a random position with probability `mutation_rate`.

The random numbers use the prototype's mulberry32 generator when you pass an
integer seed, so seed 42 reproduces the 6-stop example.
"""

from __future__ import annotations

import random
import time

from agent.models import Graph, TourResult
from modules.rng_util import MulberryRandom
from modules.tsp.common import clean_stops, distance_matrix, empty_tour, expand_tour, tour_cost


def order_crossover(parent1: list, parent2: list, rng: random.Random) -> list:
    """Order crossover. The child is always a permutation of the parents.

    Two cut points are chosen with rng.random(). The example in the system
    plan (cuts at positions 3..5, 1-based) is what you get when the first two
    rng.random() values fall in [0.25, 0.375) and [0.50, 0.625) for length 8.
    """
    length = len(parent1)
    if length != len(parent2):
        raise ValueError("Parents must have the same length")
    if length == 0:
        return []
    left = int(rng.random() * length)
    right = int(rng.random() * length)
    if left > right:
        left, right = right, left
    child: list = [None] * length
    used: set = set()
    for index in range(left, right + 1):
        child[index] = parent1[index]
        used.add(parent1[index])
    position = (right + 1) % length
    for offset in range(length):
        gene = parent2[(right + 1 + offset) % length]
        if gene not in used:
            child[position] = gene
            used.add(gene)
            position = (position + 1) % length
    return child


def swap_mutation(tour: list, rate: float, rng: random.Random) -> list:
    """With probability `rate` at each index, swap that index with a random one."""
    child = list(tour)
    length = len(child)
    if length == 0:
        return child
    for index in range(length):
        if rng.random() < rate:
            other = int(rng.random() * length)
            child[index], child[other] = child[other], child[index]
    return child


def genetic_algorithm(
    g: Graph,
    depot: str,
    stops: list[str],
    pop_size: int = 60,
    generations: int = 150,
    mutation_rate: float = 0.05,
    tournament_k: int = 3,
    elite: int = 2,
    seed: int = 42,
) -> TourResult:
    """Evolve a short closed tour. history[g] is the best cost after generation g."""
    if depot not in g.adj:
        raise KeyError(f"Unknown area: {depot}")
    if pop_size < tournament_k:
        raise ValueError(
            f"Population ({pop_size}) is smaller than the tournament size ({tournament_k})."
        )
    if pop_size < 1 or generations < 0:
        raise ValueError("pop_size must be >= 1 and generations must be >= 0")

    started = time.perf_counter()
    stops = clean_stops(depot, stops)
    for stop in stops:
        if stop not in g.adj:
            raise KeyError(f"Unknown area: {stop}")
    if not stops:
        return empty_tour(depot, "genetic algorithm", (time.perf_counter() - started) * 1000.0)

    matrix = distance_matrix(g, [depot, *stops])
    rng = MulberryRandom(seed)

    def cost_of(order: list[str]) -> float:
        return tour_cost(matrix, depot, order)

    def shuffle(items: list[str]) -> list[str]:
        copied = list(items)
        for index in range(len(copied) - 1, 0, -1):
            swap_with = int(rng.random() * (index + 1))
            copied[index], copied[swap_with] = copied[swap_with], copied[index]
        return copied

    population = [shuffle(stops) for _ in range(pop_size)]

    def evaluate(tours: list[list[str]]) -> list[tuple[list[str], float]]:
        scored = [(tour, cost_of(tour)) for tour in tours]
        scored.sort(key=lambda item: item[1])
        return scored

    def pick(scored: list[tuple[list[str], float]]) -> list[str]:
        winner = None
        winner_cost = None
        for _ in range(tournament_k):
            candidate, candidate_cost = scored[int(rng.random() * len(scored))]
            if winner is None or candidate_cost < winner_cost:
                winner = candidate
                winner_cost = candidate_cost
        return list(winner)  # type: ignore[arg-type]

    scored = evaluate(population)
    best_tour, best_cost = scored[0][0], scored[0][1]
    # Keep our own copy so later generations cannot change the recorded best.
    best_tour = list(best_tour)
    history = [best_cost]

    for _generation in range(1, generations + 1):
        next_population = [list(tour) for tour, _cost in scored[: min(elite, len(scored))]]
        while len(next_population) < pop_size:
            if len(stops) == 1:
                next_population.append(list(stops))
                continue
            child = order_crossover(pick(scored), pick(scored), rng)
            child = swap_mutation(child, mutation_rate, rng)
            next_population.append(child)
        scored = evaluate(next_population)
        if scored[0][1] < best_cost:
            best_cost = scored[0][1]
            best_tour = list(scored[0][0])
        history.append(best_cost)

    return TourResult(
        order=best_tour,
        cost_km=best_cost,
        full_path=expand_tour(g, depot, best_tour),
        runtime_ms=(time.perf_counter() - started) * 1000.0,
        method="genetic algorithm",
        history=history,
    )

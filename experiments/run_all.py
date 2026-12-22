# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: experiments/run_all.py - Run experiments E1-E8 and write CSV tables
# Calls modules owned by Taha, Joty, Hamim, and Fardin
# ------------------------------------------------------------

"""Run experiments E1-E8 and write CSV tables under results/.

    python experiments/run_all.py

Every random choice uses a fixed seed, so a second run writes the same numbers.
The CSV files are the numbers behind the tables in the app and the guide.
"""

from __future__ import annotations

import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pandas as pd

from agent.controller import DeliveryAgent
from agent.data_io import load_config, load_orders, load_riders, load_slots
from agent.models import Conditions, Order
from modules.csp.rider_scheduler import demo_orders, demo_riders, solve_schedule
from modules.game.rival_couriers import minimax, new_game
from modules.graph.map_graph import load_graph
from modules.ml.simulate_history import simulate_history
from modules.ml.train import train_and_evaluate
from modules.search.informed import astar, greedy_best_first
from modules.search.uninformed import bfs, dfs, ids, ucs
from modules.tsp.brute_force import brute_force
from modules.tsp.ga import genetic_algorithm
from modules.tsp.nearest_neighbour import nearest_neighbour
from modules.uncertainty.bayes import empirical_late_rate, estimate_params, posterior_late

OUT = ROOT / "results"
PAIRS = [
    ("Mohammadpur", "Bashundhara"),
    ("Old Dhaka", "Uttara"),
    ("Uttara", "Motijheel"),
    ("Mirpur 10", "Khilgaon"),
    ("Dhanmondi", "Bashundhara"),
    ("Airport", "Old Dhaka"),
    ("Banani", "Shahbag"),
    ("Gulshan 2", "Mohammadpur"),
    ("Badda", "Dhanmondi"),
    ("Farmgate", "Malibagh"),
]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    graph = load_graph()
    print("E1 search on 10 pairs")
    e1(graph)
    print("E2 A* vs UCS on all pairs")
    e2(graph)
    print("E3 TSP")
    e3(graph)
    print("E4 CSP")
    e4()
    print("E5 Bayes vs counts")
    e5()
    print("E6 machine learning")
    e6()
    print("E7 full agent")
    e7(graph)
    print("E8 game")
    e8()
    print(f"Wrote tables to {OUT}")


def e1(graph) -> None:
    rows = []
    algos = {
        "BFS": bfs,
        "DFS": dfs,
        "UCS": ucs,
        "IDS": ids,
        "Greedy": greedy_best_first,
        "A*": astar,
    }
    for start, goal in PAIRS:
        for name, function in algos.items():
            result = function(graph, start, goal)
            rows.append(
                {
                    "start": start,
                    "goal": goal,
                    "algorithm": name,
                    "km": result.cost_km,
                    "expanded": result.expanded,
                    "ms": round(result.runtime_ms, 3),
                }
            )
    pd.DataFrame(rows).to_csv(OUT / "e1_search.csv", index=False)


def e2(graph) -> None:
    areas = list(graph.adj)
    ucs_nodes = []
    astar_nodes = []
    for source in areas:
        for target in areas:
            if source == target:
                continue
            ucs_nodes.append(ucs(graph, source, target).expanded)
            astar_nodes.append(astar(graph, source, target).expanded)
    saved = 1 - (sum(astar_nodes) / sum(ucs_nodes))
    pd.DataFrame(
        [
            {
                "pairs": len(ucs_nodes),
                "mean_ucs_expanded": sum(ucs_nodes) / len(ucs_nodes),
                "mean_astar_expanded": sum(astar_nodes) / len(astar_nodes),
                "fraction_nodes_saved": saved,
            }
        ]
    ).to_csv(OUT / "e2_astar_vs_ucs.csv", index=False)


def e3(graph) -> None:
    rng = random.Random(1)
    areas = [name for name in graph.adj if name != "Karwan Bazar"]
    rows = []
    for n_stops in (5, 6, 7, 8):
        for index in range(20):
            stops = rng.sample(areas, n_stops)
            nn = nearest_neighbour(graph, "Karwan Bazar", stops)
            ga = genetic_algorithm(graph, "Karwan Bazar", stops, seed=index)
            exact = brute_force(graph, "Karwan Bazar", stops)
            rows.append(
                {
                    "stops": n_stops,
                    "instance": index,
                    "nn_km": nn.cost_km,
                    "ga_km": ga.cost_km,
                    "optimal_km": exact.cost_km,
                    "nn_gap": (nn.cost_km - exact.cost_km) / exact.cost_km,
                    "ga_gap": (ga.cost_km - exact.cost_km) / exact.cost_km,
                }
            )
    for index in range(10):
        stops = rng.sample(areas, 12)
        nn = nearest_neighbour(graph, "Karwan Bazar", stops)
        ga = genetic_algorithm(graph, "Karwan Bazar", stops, seed=100 + index)
        rows.append(
            {
                "stops": 12,
                "instance": index,
                "nn_km": nn.cost_km,
                "ga_km": ga.cost_km,
                "optimal_km": None,
                "nn_gap": None,
                "ga_gap": None,
            }
        )
    pd.DataFrame(rows).to_csv(OUT / "e3_tsp.csv", index=False)


def e4() -> None:
    labels = ["10:00–12:00", "12:00–14:00", "14:00–16:00", "16:00–18:00"]
    riders = demo_riders()
    rows = []
    batches = [("default", demo_orders(False)), ("impossible", demo_orders(True))]
    rng = random.Random(4)
    zones = ["North", "Central", "South"]
    for index in range(30):
        orders = []
        for n in range(rng.randint(6, 8)):
            start = rng.randint(0, 2)
            orders.append(
                Order(
                    f"e{index}_{n}",
                    zones[n % 3],
                    "parcel",
                    window=(start, min(3, start + rng.randint(0, 2))),
                    zone=rng.choice(zones),
                )
            )
        batches.append((f"random_{index}", orders))
    for name, orders in batches:
        for mrv, fc, setting in (
            (False, False, "plain"),
            (True, False, "mrv"),
            (False, True, "fc"),
            (True, True, "mrv_fc"),
        ):
            started = time.perf_counter()
            result = solve_schedule(orders, riders, labels, mrv, fc)
            rows.append(
                {
                    "instance": name,
                    "setting": setting,
                    "solved": result.assignment is not None,
                    "backtracks": result.backtracks,
                    "assignments": result.assignments,
                    "ms": round((time.perf_counter() - started) * 1000, 2),
                }
            )
    pd.DataFrame(rows).to_csv(OUT / "e4_csp.csv", index=False)


def e5() -> None:
    frame = simulate_history(1200, 2026, path=None)
    learned = estimate_params(frame)
    rows = []
    for rain, rush in ((True, True), (True, False), (False, True), (False, False)):
        bayes = posterior_late(learned, rain, rush)["posterior"]
        counted = empirical_late_rate(frame, rain, rush)
        rows.append(
            {
                "rain": rain,
                "rush": rush,
                "bayes_from_data": bayes,
                "counted_rate": counted,
                "absolute_difference": abs(bayes - counted),
            }
        )
    pd.DataFrame(rows).to_csv(OUT / "e5_bayes.csv", index=False)


def e6() -> None:
    frame = simulate_history(1200, 2026, path=None)
    metrics = train_and_evaluate(frame, seed=7)
    metrics.to_csv(OUT / "e6_ml.csv", index=False)


def e7(graph) -> None:
    agent = DeliveryAgent(graph, load_config())
    riders = load_riders()
    slot_labels = load_slots()
    sample = load_orders()
    scenarios = [
        ("dashboard", sample, Conditions(55, 11, True)),
        ("clear_afternoon", sample, Conditions(30, 15, False)),
    ]
    areas = [name for name in graph.adj if name != "Karwan Bazar"]
    many = [Order(f"b{i}", areas[i], "parcel", window=(0, 3)) for i in range(12)]
    scenarios.append(("twelve_stops", many, Conditions(55, 11, True)))
    rows = []
    for name, batch, conditions in scenarios:
        plan = agent.run(batch, riders, slot_labels, conditions)
        late = [order.p_late_bayes for order in plan.orders if order.p_late_bayes is not None]
        rows.append(
            {
                "scenario": name,
                "orders": len(batch),
                "km": plan.total_km,
                "method": plan.tour.method,
                "fuzzy_delay_min": round(plan.fuzzy_delay_min, 2),
                "mean_p_late_bayes": sum(late) / len(late) if late else None,
                "csp_solved": plan.schedule.assignment is not None,
                "utility": plan.utility,
            }
        )
    pd.DataFrame(rows).to_csv(OUT / "e7_agent.csv", index=False)


def e8() -> None:
    rows = []
    for seed in range(10):
        state = new_game(seed)
        for depth in (2, 4, 6):
            move, value, pruned = minimax(state, depth, True)
            full_move, full_value, full_nodes = minimax(state, depth, False)
            rows.append(
                {
                    "seed": seed,
                    "depth": depth,
                    "move": move,
                    "value": round(value, 2),
                    "same_move": move == full_move,
                    "minimax_nodes": full_nodes,
                    "alphabeta_nodes": pruned,
                    "values_match": abs(value - full_value) < 1e-6,
                }
            )
    pd.DataFrame(rows).to_csv(OUT / "e8_game.csv", index=False)


if __name__ == "__main__":
    main()

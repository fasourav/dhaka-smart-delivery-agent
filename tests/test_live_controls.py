# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_live_controls.py - Live controls test cases
# ------------------------------------------------------------

"""Live Agent Run helpers: blocked roads, order/rider edits, unreachable stops."""

import math

import pytest

from agent.controller import DeliveryAgent
from agent.data_io import load_config, load_orders, load_riders, load_slots
from agent.models import Conditions, Order
from modules.chat.parser import parse_command
from modules.graph.map_graph import load_graph, shortest_distances
from modules.live.state import (
    active_riders,
    clone_orders,
    clone_riders,
    graph_with_blocked_roads,
    list_road_labels,
    next_order_id,
    order_from_fields,
    orders_from_key,
    orders_from_rows,
    orders_key,
    parse_road_label,
    riders_from_key,
    riders_from_rows,
    riders_key,
    road_label,
    split_reachable_orders,
    unreachable_areas,
)
from modules.search.informed import astar


def test_road_labels_round_trip_and_block_a_copy():
    graph = load_graph()
    labels = list_road_labels(graph)
    assert "Banani ↔ Mohakhali" in labels
    assert parse_road_label("Mohakhali ↔ Banani") == ("Banani", "Mohakhali")
    assert parse_road_label("Karwan Bazar to Mohakhali") == ("Karwan Bazar", "Mohakhali")
    blocked = graph_with_blocked_roads(graph, [("Mohakhali", "Banani")])
    assert astar(graph, "Mohakhali", "Banani").found
    longer = astar(blocked, "Mohakhali", "Banani")
    assert longer.found
    assert longer.cost_km > astar(graph, "Mohakhali", "Banani").cost_km
    # The original graph is unchanged, so the demo baseline stays reproducible.
    assert any(name == "Banani" for name, _km in graph.adj["Mohakhali"])
    assert road_label("Banani", "Mohakhali") == "Banani ↔ Mohakhali"


def test_blocking_uttara_airport_cuts_uttara_off():
    graph = load_graph()
    blocked = graph_with_blocked_roads(graph, ["Uttara ↔ Airport"])
    missing = unreachable_areas(blocked, "Karwan Bazar")
    assert missing == ["Uttara"]
    kept, skipped = split_reachable_orders(blocked, "Karwan Bazar", load_orders())
    assert [order.order_id for order in skipped] == ["o2"]
    assert all(order.area != "Uttara" for order in kept)
    assert math.isinf(shortest_distances(blocked, "Karwan Bazar")["Uttara"])


def test_order_and_rider_helpers_validate_and_round_trip():
    orders = clone_orders(load_orders())
    riders = clone_riders(load_riders())
    assert next_order_id(orders) == "o7"
    areas = list(load_graph().adj)
    added, error = order_from_fields("o7", "Banani", "medicine", express=True, areas=areas)
    assert error is None and added is not None
    orders.append(added)
    key = orders_key(orders)
    restored = orders_from_key(key)
    assert [order.order_id for order in restored] == [order.order_id for order in orders]
    parsed, errors = orders_from_rows(
        [
            {"id": "", "area": "", "type": ""},
            {
                "id": "o8",
                "area": "Banani",
                "type": "food",
                "fragile": False,
                "heavy": True,
                "window_start": 0,
                "window_end": 1,
            },
            {"id": "bad", "area": "Nowhere", "type": "parcel"},
        ],
        areas,
    )
    assert [order.order_id for order in parsed] == ["o8"]
    assert parsed[0].heavy is True
    assert any("Nowhere" in message for message in errors)

    rider_rows = [
        {
            "rider_id": "Rahim",
            "vehicle": "bike",
            "capacity": 1,
            "zones": "North;Central",
            "max_items": 8,
            "shift_start": 8,
            "shift_end": 18,
        },
        {"rider_id": "", "vehicle": "", "capacity": ""},
        {"rider_id": "Nila", "vehicle": "car", "capacity": 2, "zones": ["South"]},
    ]
    parsed_riders, rider_errors = riders_from_rows(rider_rows)
    assert rider_errors == []
    assert [rider.rider_id for rider in parsed_riders] == ["Rahim", "Nila"]
    working = active_riders(riders, ["Sumi", "Jamal"])
    assert [rider.rider_id for rider in working] == ["Rahim", "Karim"]
    assert riders_from_key(riders_key(working))[0].rider_id == "Rahim"


def test_agent_run_with_live_edits_blocked_roads_and_unreachable(config):
    graph = load_graph()
    agent = DeliveryAgent(graph, config)
    orders = load_orders()
    riders = load_riders()
    slots = load_slots()
    conditions = Conditions(55, 11, True)

    baseline = agent.run(orders, riders, slots, conditions)
    assert baseline.total_km == pytest.approx(96.7, abs=1e-9)

    extra = list(orders) + [Order("o7", "Banani", "medicine", express=True, window=(0, 1))]
    grown = agent.run(extra, riders, slots, conditions)
    assert any(order.order_id == "o7" and order.priority == "URGENT" for order in grown.orders)
    assert grown.total_km != pytest.approx(baseline.total_km, abs=1e-9) or len(grown.orders) == 7

    fewer = agent.run(orders, riders[:2], slots, conditions)
    assert fewer.schedule.message
    assert fewer.total_km > 0

    blocked = graph_with_blocked_roads(graph, [("Mohakhali", "Banani"), ("Gulshan 2", "Banani")])
    rerouted = DeliveryAgent(blocked, config).run(orders, riders, slots, conditions, graph=blocked)
    assert rerouted.schedule.assignment is not None
    for tour in rerouted.rider_tours.values():
        path = tour.full_path
        for left, right in zip(path, path[1:]):
            assert {left, right} != {"Mohakhali", "Banani"}
            assert {left, right} != {"Gulshan 2", "Banani"}

    cut = graph_with_blocked_roads(graph, [("Uttara", "Airport")])
    rescued = DeliveryAgent(cut, config).run(orders, riders, slots, conditions, graph=cut)
    assert all(order.area != "Uttara" for order in rescued.orders)
    assert any("Unreachable" in line and "Uttara" in line for line in rescued.log)
    assert rescued.total_km > 0


def test_chat_accepts_block_without_the_word_road():
    command = parse_command("block Mohakhali to Banani")
    assert command is not None
    assert command["kind"] == "block_road"
    assert command["start"] == "Mohakhali"
    assert command["end"] == "Banani"


def test_empty_live_batch_still_plans(config):
    plan = DeliveryAgent(load_graph(), load_config()).run(
        [], load_riders(), load_slots(), Conditions(55, 11, True)
    )
    assert plan.orders == []
    assert plan.total_km == 0.0
    none_active = DeliveryAgent(load_graph(), load_config()).run(
        load_orders(), [], load_slots(), Conditions(55, 11, True)
    )
    assert none_active.schedule.assignment is None
    assert "No riders" in none_active.schedule.message

# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_integration.py - Full agent pipeline test cases
# ------------------------------------------------------------

"""M12. One full agent run on the dashboard sample, plus the fallbacks."""

import time

import pytest

from agent.controller import DeliveryAgent
from agent.models import Conditions, Order
from agent.utility import utility, weights_from_config
from modules.graph.map_graph import load_graph, shortest_distances
from modules.rng_util import round1


def _agent(config, **overrides):
    merged = dict(config)
    merged.update(overrides)
    return DeliveryAgent(load_graph(), merged)


def test_dashboard_sample(config, dashboard_orders, dashboard_riders, slots):
    agent = _agent(config)
    started = time.perf_counter()
    plan = agent.run(
        dashboard_orders,
        dashboard_riders,
        slots,
        Conditions(traffic=55, hour=11, rain=True),
    )
    # Includes a one-time neural-net train when models/ is empty. After that it is much faster.
    assert time.perf_counter() - started < 20
    by_id = {order.order_id: order for order in plan.orders}
    assert by_id["o1"].priority == "URGENT"
    assert by_id["o2"].priority == "HIGH"
    assert by_id["o3"].priority == "NORMAL"
    assert by_id["o4"].priority == "NORMAL"
    assert by_id["o5"].priority == "LOW"
    assert by_id["o6"].priority == "HIGH"
    # Old Dhaka is exactly 8.0 km, so fragile o4 is not "far" and stays on a bike.
    # o5 is heavy, so it needs a car. Food that is far gets a cold box.
    assert by_id["o4"].vehicle == "bike"
    assert by_id["o5"].vehicle == "car"
    assert by_id["o1"].vehicle == "bike"
    assert by_id["o2"].cold_box is True
    assert by_id["o6"].cold_box is True
    # Three riders each get their own tour. 96.7 km is the sum, not one shared tour.
    assert plan.total_km == pytest.approx(96.7, abs=1e-9)
    assert set(plan.rider_tours) == {"Rahim", "Karim", "Jamal"}
    assert plan.total_km == pytest.approx(
        sum(tour.cost_km for tour in plan.rider_tours.values()), abs=1e-9
    )
    assert plan.schedule.assignment is not None
    assert plan.explanations and plan.explanations[0]["expert_rules"]
    assert plan.fuzzy_delay_min == pytest.approx(22.4, abs=0.1)
    assert plan.orders[0].p_late_bayes == pytest.approx(0.3553, abs=1e-3)
    assert plan.utility == pytest.approx(utility(plan, weights_from_config(config)), abs=1e-9)


def test_same_input_is_deterministic(config, dashboard_orders, dashboard_riders, slots):
    agent = _agent(config)
    conditions = Conditions(traffic=55, hour=11, rain=True)
    first = agent.run(dashboard_orders, dashboard_riders, slots, conditions)
    second = agent.run(dashboard_orders, dashboard_riders, slots, conditions)
    assert first.total_km == second.total_km
    assert first.utility == second.utility
    assert [(o.order_id, o.priority, o.vehicle) for o in first.orders] == [
        (o.order_id, o.priority, o.vehicle) for o in second.orders
    ]
    assert first.schedule.assignment == second.schedule.assignment


def test_python_fallback_still_plans(config, dashboard_orders, dashboard_riders, slots):
    agent = _agent(config, prolog="python")
    plan = agent.run(dashboard_orders, dashboard_riders, slots, Conditions(55, 11, True))
    assert any("fallback" in line.lower() for line in plan.log)
    assert plan.total_km == pytest.approx(96.7, abs=1e-9)
    assert all(order.vehicle in {"bike", "car"} for order in plan.orders)


def test_infeasible_csp_does_not_crash(config, dashboard_riders, slots):
    # Two heavy (car) orders in the North, both only in the first slot.
    # Only Jamal is a car who covers the North, and his capacity is 1.
    orders = [
        Order("x1", "Uttara", "electronics", heavy=True, window=(0, 0)),
        Order("x2", "Airport", "electronics", heavy=True, window=(0, 0)),
    ]
    plan = _agent(config).run(orders, dashboard_riders, slots, Conditions(20, 10, False))
    assert plan.schedule.assignment is None
    assert plan.schedule.message
    assert plan.total_km > 0


def test_raising_the_km_weight_lowers_utility_by_exactly_the_difference(
    config, dashboard_orders, dashboard_riders, slots
):
    plan = _agent(config).run(dashboard_orders, dashboard_riders, slots, Conditions(55, 11, True))
    weights = weights_from_config(config)
    old = utility(plan, weights)
    updated = dict(weights)
    updated["km"] = weights["km"] + 0.3
    new = utility(plan, updated)
    assert old - new == pytest.approx(0.3 * plan.total_km, abs=1e-9)


def test_old_dhaka_driving_distance(graph):
    # OSRM driving distance, rounded to 0.1 km. The "exactly 8 km is not far"
    # rule is still tested in test_logic with a hand-set distance.
    distance = round1(shortest_distances(graph, "Karwan Bazar")["Old Dhaka"])
    assert distance == pytest.approx(6.3, abs=0.05)

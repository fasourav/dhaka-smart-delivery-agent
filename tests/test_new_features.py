# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: tests/test_new_features.py - Re-planning, chat, tours, explanations, learning
# ------------------------------------------------------------

"""Re-planning, chat, multi-rider tours, explanations, and learning."""

import pytest

from agent.controller import DeliveryAgent
from agent.data_io import load_config, load_orders, load_riders, load_slots
from agent.models import Conditions, Order
from modules.chat.parser import apply_chat, parse_command
from modules.graph.map_graph import load_graph
from modules.learning.history import append_day, outcomes_from_plan, retrain_fast
from modules.ml.simulate_history import simulate_history
from modules.replan.day import simulate_day
from modules.replan.replan import PlanEvent, replan, without_edge
from modules.search.informed import astar


@pytest.fixture
def world():
    graph = load_graph()
    agent = DeliveryAgent(graph, load_config())
    orders = load_orders()
    riders = load_riders()
    slots = load_slots()
    conditions = Conditions(55, 11, True)
    plan = agent.run(orders, riders, slots, conditions)
    return {
        "graph": graph,
        "agent": agent,
        "orders": orders,
        "riders": riders,
        "slots": slots,
        "conditions": conditions,
        "plan": plan,
    }


def test_three_riders_each_have_a_tour(world):
    plan = world["plan"]
    assert set(plan.rider_tours) == {"Rahim", "Karim", "Jamal"}
    assert 2 <= len(plan.rider_tours) <= 3
    assigned = plan.schedule.assignment
    for order in plan.orders:
        rider_id = assigned[order.order_id][0]
        assert order.area in plan.rider_tours[rider_id].order or order.area == "Karwan Bazar"
    assert plan.total_km == pytest.approx(96.7, abs=1e-9)


def test_why_panel_covers_every_module(world):
    card = next(item for item in world["plan"].explanations if item["order_id"] == "o1")
    assert "R1" in card["expert_rules"][0]
    assert card["vehicle"] == "bike"
    assert card["fuzzy_rules"]
    assert card["bayes"]["posterior"] == pytest.approx(0.3553, abs=1e-3)
    assert card["ml"]["p_late"] is not None
    assert any("window" in line.lower() or "slot" in line.lower() for line in card["csp"])


def test_rain_does_not_rebuild_tours(world):
    result = replan(
        world["agent"],
        world["plan"],
        world["orders"],
        world["riders"],
        world["slots"],
        world["conditions"],
        PlanEvent("conditions", {"rain": False, "traffic": 10, "hour": 15}),
    )
    assert "tsp" not in result.steps_rerun
    assert "bayes" in result.steps_rerun
    assert result.after_km == pytest.approx(result.before_km, abs=1e-9)
    assert result.plan.orders[0].p_late_bayes != pytest.approx(
        world["plan"].orders[0].p_late_bayes, abs=1e-4
    )


def test_blocking_a_used_road_can_change_a_path(world):
    graph = world["graph"]
    direct = astar(graph, "Gulshan 2", "Banani").cost_km
    longer = astar(without_edge(graph, "Gulshan 2", "Banani"), "Gulshan 2", "Banani").cost_km
    assert longer > direct
    result = replan(
        world["agent"],
        world["plan"],
        world["orders"],
        world["riders"],
        world["slots"],
        world["conditions"],
        PlanEvent("block_road", {"start": "Mohakhali", "end": "Gulshan 1"}),
    )
    assert "tsp" in result.steps_rerun
    assert "priority" not in result.steps_rerun
    assert result.plan.schedule.assignment == world["plan"].schedule.assignment


def test_new_order_and_missing_rider(world):
    extra = Order("o9", "Banani", "medicine", express=True, window=(0, 1))
    added = replan(
        world["agent"],
        world["plan"],
        world["orders"],
        world["riders"],
        world["slots"],
        world["conditions"],
        PlanEvent("new_order", {"order": extra}),
    )
    assert len(added.plan.orders) == 7
    assert any(order.order_id == "o9" and order.priority == "URGENT" for order in added.plan.orders)
    gone = replan(
        world["agent"],
        world["plan"],
        world["orders"],
        world["riders"],
        world["slots"],
        world["conditions"],
        PlanEvent("rider_unavailable", {"rider_id": "Rahim"}),
    )
    assert "csp" in gone.steps_rerun
    if gone.plan.schedule.assignment:
        assert all(pair[0] != "Rahim" for pair in gone.plan.schedule.assignment.values())


def test_simulated_day_has_five_moments(world):
    timeline = simulate_day(
        world["agent"], world["orders"], world["riders"], world["slots"], Conditions(40, 8, False)
    )
    assert [moment["event"] for moment in timeline] == [
        "morning plan",
        "new_order",
        "conditions",
        "block_road",
        "rider_unavailable",
    ]
    assert timeline[1]["n_orders"] == timeline[0]["n_orders"] + 1
    assert "tsp" not in timeline[2]["steps"]
    assert "tsp" in timeline[3]["steps"]


def test_chat_commands(world):
    assert parse_command("fly to the moon") is None
    assert parse_command("it is raining")["rain"] is True
    assert parse_command("add an urgent medicine order to Banani")["area"] == "Banani"
    assert parse_command("block road Mohakhali to Gulshan 1")["end"] == "Gulshan 1"
    state = {
        "orders": world["orders"],
        "conditions": world["conditions"],
        "blocked": [],
        "areas": list(world["graph"].adj),
        "plan": world["plan"],
        "graph": world["graph"],
    }
    reply, state = apply_chat(
        "why is o1 urgent?", state, world["agent"], world["riders"], world["slots"]
    )
    assert "URGENT" in reply
    reply, state = apply_chat(
        "show Rahim route", state, world["agent"], world["riders"], world["slots"]
    )
    assert "Rahim" in reply and "km" in reply
    reply, state = apply_chat(
        "nonsense please", state, world["agent"], world["riders"], world["slots"]
    )
    assert "didn't understand" in reply
    before = state["plan"].total_km
    reply, state = apply_chat(
        "block road Mohakhali to Gulshan 1", state, world["agent"], world["riders"], world["slots"]
    )
    assert "Blocked" in reply
    assert state["plan"].total_km >= before - 0.05


def test_learning_appends_and_retrains(world):
    history = simulate_history(80, 2026, path=None)
    day = outcomes_from_plan(world["plan"], world["conditions"], seed=3)
    grown = append_day(history, day)
    assert len(grown) == len(history) + len(world["plan"].orders)
    scores = retrain_fast(grown, seed=7)
    assert 0.0 <= scores["tree"] <= 1.0
    assert 0.0 <= scores["nb"] <= 1.0

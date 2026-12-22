# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: modules/replan/day.py - Simulated working day
# Uses Fardin's replan helper and the agent controller
# ------------------------------------------------------------

"""A simulated working day, so the sense-think-act loop is visible.

The clock is not the real clock. It is a short list of moments. The morning
builds a full plan. Each later moment applies one event and recomputes only
the steps that event affects.
"""

from __future__ import annotations

from agent.controller import DeliveryAgent
from agent.models import Conditions, Order, Rider
from modules.replan.replan import PlanEvent, replan, without_edge


def simulate_day(
    agent: DeliveryAgent,
    orders: list[Order],
    riders: list[Rider],
    slots: list[str],
    conditions: Conditions,
    depot: str = "Karwan Bazar",
) -> list[dict]:
    """Morning plan, then four events. Each dict is one moment on the timeline."""
    rider_id = "Rahim"
    if not any(rider.rider_id == rider_id for rider in riders):
        rider_id = riders[0].rider_id if riders else "Rahim"
    events: list[tuple[str, PlanEvent]] = [
        (
            "10:30  new urgent order",
            PlanEvent(
                "new_order",
                {"order": Order("o-extra", "Banani", "medicine", express=True, window=(0, 1))},
            ),
        ),
        ("12:00  rain starts", PlanEvent("conditions", {"rain": True, "traffic": 80, "hour": 12})),
        (
            "13:15  road blocked",
            PlanEvent("block_road", {"start": "Mohakhali", "end": "Gulshan 1"}),
        ),
        ("15:00  rider unavailable", PlanEvent("rider_unavailable", {"rider_id": rider_id})),
    ]

    graph = agent.graph
    working_orders = list(orders)
    working_riders = list(riders)
    working_conditions = conditions
    plan = agent.run(
        working_orders, working_riders, slots, working_conditions, depot=depot, graph=graph
    )
    timeline = [
        _moment(
            "08:00  morning plan",
            "morning plan",
            plan,
            ["full pipeline"],
            [
                f"Planned {len(plan.orders)} orders, {plan.total_km:.1f} km across "
                f"{len(plan.rider_tours)} rider tour(s)."
            ],
        )
    ]

    for label, event in events:
        result = replan(
            agent,
            plan,
            working_orders,
            working_riders,
            slots,
            working_conditions,
            event,
            depot=depot,
            graph=graph,
        )
        plan = result.plan
        if event.kind == "new_order":
            working_orders = [*working_orders, event.detail["order"]]
        elif event.kind == "conditions":
            working_conditions = Conditions(
                traffic=float(event.detail.get("traffic", working_conditions.traffic)),
                hour=int(event.detail.get("hour", working_conditions.hour)),
                rain=bool(event.detail.get("rain", working_conditions.rain)),
            )
        elif event.kind == "block_road":
            graph = without_edge(graph, event.detail["start"], event.detail["end"])
        elif event.kind == "rider_unavailable":
            gone = event.detail["rider_id"]
            working_riders = [rider for rider in working_riders if rider.rider_id != gone]
        timeline.append(_moment(label, event.kind, plan, result.steps_rerun, result.changes))
    return timeline


def _moment(label, kind, plan, steps, changes) -> dict:
    return {
        "time": label,
        "event": kind,
        "steps": steps,
        "changes": changes,
        "total_km": plan.total_km,
        "utility": plan.utility,
        "n_orders": len(plan.orders),
        "plan": plan,
    }

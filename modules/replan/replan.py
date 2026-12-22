# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: modules/replan/replan.py - Dynamic re-planning after one event
# Re-runs Fardin's controller; events touch Joty, Taha, and Hamim steps
# ------------------------------------------------------------

"""Dynamic re-planning. An event changes one thing. Only the steps that depend on it run again.

| Event | What is recomputed | What is kept |
|---|---|---|
| traffic or rain | fuzzy delay, Bayes, neural-net probability, utility | priorities, vehicles, CSP, tours |
| a road is blocked | shortest paths and each rider's tour, then the risk numbers | priorities, vehicles, CSP assignment |
| a new order | priority, vehicle, CSP, tours, risk | the other orders' old facts are recomputed with it |
| a rider is unavailable | CSP and tours, then risk | priorities and vehicles |

The result includes a before/after note so the screen can show the diff.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from agent.controller import DeliveryAgent
from agent.models import AgentPlan, Conditions, Graph, Order, Rider


@dataclass
class PlanEvent:
    kind: str
    detail: dict = field(default_factory=dict)


@dataclass
class ReplanResult:
    plan: AgentPlan
    steps_rerun: list[str]
    changes: list[str]
    before_km: float
    after_km: float


def without_edge(graph: Graph, start: str, end: str) -> Graph:
    """A copy of the graph with one undirected road removed."""
    blocked = {start, end}

    def keep(node: str, neighbour: str) -> bool:
        return {node, neighbour} != blocked

    adj = {
        node: [(neighbour, km) for neighbour, km in nbrs if keep(node, neighbour)]
        for node, nbrs in graph.adj.items()
    }
    return Graph(adj=adj, pos=graph.pos, zone=graph.zone, latlon=dict(graph.latlon))


def replan(
    agent: DeliveryAgent,
    plan: AgentPlan,
    orders: list[Order],
    riders: list[Rider],
    slots: list[str],
    conditions: Conditions,
    event: PlanEvent,
    depot: str = "Karwan Bazar",
    graph: Graph | None = None,
) -> ReplanResult:
    """Apply one event and return the new plan plus a short diff."""
    graph = graph or agent.graph
    before_km = plan.total_km
    kind = event.kind

    if kind == "conditions":
        updated = replace(
            conditions,
            traffic=float(event.detail.get("traffic", conditions.traffic)),
            hour=int(event.detail.get("hour", conditions.hour)),
            rain=bool(event.detail.get("rain", conditions.rain)),
        )
        # Conditions only: rescore Hamim's risk numbers; keep Joty/Taha steps
        new_plan = agent.rescore(plan, updated, graph, riders, slots)
        steps = ["fuzzy", "bayes", "ml", "utility"]
        changes = [
            f"Conditions changed. Tours stay {new_plan.total_km:.1f} km "
            f"(they do not depend on rain or the traffic slider).",
            (
                f"Bayes P(late) is now {new_plan.orders[0].p_late_bayes:.3f} "
                f"and the fuzzy delay is {new_plan.fuzzy_delay_min:.1f} min."
                if new_plan.orders
                else "No orders to rescore."
            ),
        ]
    elif kind == "block_road":
        start = event.detail["start"]
        end = event.detail["end"]
        blocked = without_edge(graph, start, end)
        # Blocked road: rebuild Taha's tours, then rescore Hamim's risk numbers
        new_plan = agent.reroute(plan, blocked, orders, conditions, depot)
        steps = ["search", "tsp", "eta", "ml", "utility"]
        changes = [
            f"Removed the road {start} — {end}.",
            f"Rider tours recomputed: {before_km:.1f} km before, {new_plan.total_km:.1f} km after.",
        ]
        if abs(new_plan.total_km - before_km) < 0.05:
            changes.append(
                "The total length did not change: that road was not on the shortest paths in use, "
                "or another road has the same length."
            )
    elif kind == "new_order":
        extra: Order = event.detail["order"]
        new_plan = agent.run([*orders, extra], riders, slots, conditions, depot=depot, graph=graph)
        steps = ["priority", "vehicle", "csp", "tsp", "fuzzy", "bayes", "ml", "utility"]
        changes = [
            f"New order {extra.order_id} to {extra.area} ({extra.type}).",
            f"Its priority is { _priority(new_plan, extra.order_id) }.",
            f"Total tour length {before_km:.1f} km -> {new_plan.total_km:.1f} km.",
        ]
    elif kind == "rider_unavailable":
        rider_id = event.detail["rider_id"]
        still_here = [rider for rider in riders if rider.rider_id != rider_id]
        new_plan = agent.run(orders, still_here, slots, conditions, depot=depot, graph=graph)
        steps = ["csp", "tsp", "eta", "ml", "utility"]
        changes = [
            f"{rider_id} is unavailable, so the scheduler ran again without them.",
            "Priorities and vehicle choices were kept (they do not depend on who is working).",
        ]
        if new_plan.schedule.assignment is None:
            changes.append(new_plan.schedule.message)
        else:
            used = sorted({pair[0] for pair in new_plan.schedule.assignment.values()})
            changes.append("Riders now used: " + ", ".join(used) + ".")
    else:
        raise ValueError(f"Unknown event kind: {kind}")

    new_plan.log.append("Re-planned steps: " + ", ".join(steps) + ".")
    for line in changes:
        new_plan.log.append(line)
    return ReplanResult(new_plan, steps, changes, before_km, new_plan.total_km)


def _priority(plan: AgentPlan, order_id: str) -> str:
    for order in plan.orders:
        if order.order_id == order_id:
            return order.priority or "unset"
    return "missing"

# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: agent/controller.py - Agent controller that runs the whole pipeline
# Calls Taha (map/TSP/A*), Joty (expert/Prolog/CSP/Why), Hamim (fuzzy/Bayes/ML/U)
# ------------------------------------------------------------

"""M12. The agent controller. One call runs the whole pipeline.

Order of steps:

  1. Expert system   -> priority of each order
  2. Prolog rules    -> bike or car, and cold box
  3. CSP             -> which rider and which time slot
  4. TSP + A*        -> one tour per rider (only their stops)
  5. Fuzzy + Bayes + neural net -> delay and P(late)
  6. Utility U       -> one number for the whole plan
  7. Why cards       -> the explanation panel

rescore() and reroute() exist so a later event can redo only the steps
that the event actually changes. See modules/replan/replan.py.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, replace
from datetime import datetime

from agent.models import AgentPlan, Conditions, Graph, Order, Rider, TourResult
from agent.utility import utility, weights_from_config
from modules.csp.rider_scheduler import legal_assignment, solve_schedule
from modules.expert.priority_rules import forward_chain, load_rules, prioritise
from modules.explain.why import csp_reasons, explain_order
from modules.fuzzy.delay_fis import DelayFIS
from modules.graph.map_graph import shortest_distances
from modules.logic.prolog_bridge import PrologRules
from modules.ml.predict import load_models
from modules.ml.train import probability
from modules.paths import project_root
from modules.rng_util import round1
from modules.routing.multi_rider import build_rider_tours, total_km
from modules.search.informed import astar
from modules.tsp.brute_force import brute_force
from modules.tsp.common import empty_tour
from modules.tsp.nearest_neighbour import nearest_neighbour
from modules.uncertainty.bayes import is_rush_hour, load_params, posterior_late


class DeliveryAgent:
    """Utility-based delivery agent. Construct once, call run() for each batch."""

    def __init__(self, graph: Graph, config: dict) -> None:
        self.graph = graph
        self.config = config
        self.rules = load_rules()
        self.fuzzy = DelayFIS()
        self.bayes_params = load_params()
        engine = config.get("prolog", "auto")
        self.prolog = PrologRules(engine=None if engine in {None, "auto"} else engine)

    def run(
        self,
        orders: list[Order],
        riders: list[Rider],
        slots: list[str],
        conditions: Conditions,
        depot: str | None = None,
        graph: Graph | None = None,
    ) -> AgentPlan:
        """Plan one batch. Does not raise if the CSP has no solution."""
        graph = graph or self.graph
        depot = depot or self.config.get("depot", "Karwan Bazar")
        if depot not in graph.adj:
            raise KeyError(f"Unknown depot: {depot}")
        log: list[str] = []
        if self.prolog.engine_name == "python":
            log.append(self.prolog.warning)

        # Map distances from the depot (Taha, Part 1)
        depot_km = {area: round1(km) for area, km in shortest_distances(graph, depot).items()}
        reachable_orders: list[Order] = []
        skipped: list[Order] = []
        for order in orders:
            if order.area not in graph.adj:
                raise KeyError(f"Unknown area on order {order.order_id}: {order.area}")
            if not math.isfinite(depot_km.get(order.area, math.inf)):
                skipped.append(order)
                continue
            reachable_orders.append(order)
        if skipped:
            names = ", ".join(f"{order.area} ({order.order_id})" for order in skipped)
            log.append(
                f"Unreachable from {depot}: {names}. Those orders were left out of this plan."
            )
        orders = reachable_orders

        # Step 1: priority - expert system (Joty, Part 2)
        prioritised = prioritise(orders, depot_km, self.rules)
        by_id = {order.order_id: order for order in prioritised}
        expert_traces = {
            order.order_id: _expert_trace(order, depot_km, self.rules) for order in orders
        }
        log.append(
            "Priority: " + ", ".join(f"{order.order_id}={order.priority}" for order in prioritised)
        )

        # Step 2: vehicle and cold box - Prolog rules (Joty, Part 2)
        self.prolog.load_order_facts(list(by_id.values()), depot_km)
        vehicles, cold, proofs = {}, {}, {}
        for order in orders:
            choice, proof = self.prolog.vehicle(order.order_id)
            vehicles[order.order_id] = choice
            cold[order.order_id] = self.prolog.needs_cold_box(order.order_id)
            proofs[order.order_id] = proof
        log.append("Vehicle: " + ", ".join(f"{oid}={vehicles[oid]}" for oid in vehicles))

        prepared = []
        for order in orders:
            previous = by_id[order.order_id]
            prepared.append(
                replace(
                    previous,
                    vehicle=vehicles[order.order_id],  # type: ignore[arg-type]
                    cold_box=cold[order.order_id],
                    zone=graph.zone[order.area],
                    distance_km=depot_km[order.area],
                )
            )

        # Step 3: rider and time slot - CSP (Joty, Part 2)
        schedule = solve_schedule(prepared, riders, slots)
        log.append(
            "CSP: "
            + (
                f"solved with {schedule.backtracks} backtracks."
                if schedule.assignment
                else schedule.message
            )
        )
        assignment = schedule.assignment
        if assignment:
            assignment, notes = legal_assignment(prepared, riders, assignment, slots)
            if notes:
                log.append("Some orders were left out: " + " ".join(notes))
            else:
                log.append("Every order fits the shift, the per-slot capacity, and the max items.")
            schedule = replace(schedule, assignment=assignment or None)
        # Step 4: routes - TSP + A* (Taha, Part 1)
        tours = build_rider_tours(
            graph, depot, prepared, schedule.assignment, self.config.get("ga", {})
        )
        if not tours:
            # Nobody was assigned. Still show one shared tour so the map is not blank.
            stops = _unique_stops(orders, depot)
            tours = {"(unassigned)": _one_tour(graph, depot, stops, self.config.get("ga", {}))}
        kilometres = total_km(tours)
        summary = _summary_tour(depot, tours, kilometres)
        names = ", ".join(f"{rider} {tour.cost_km:.1f} km" for rider, tour in tours.items())
        log.append(f"Rider tours ({len(tours)}): {names}. Total {kilometres:.1f} km.")

        # Step 5: delay and P(late) - fuzzy + Bayes + neural net (Hamim, Part 3)
        fuzzy = self.fuzzy.explain(conditions.traffic, conditions.hour)
        delay = float(fuzzy["delay"])
        rush = is_rush_hour(conditions.hour)
        bayes_detail = posterior_late(self.bayes_params, conditions.rain, rush)
        bayes_detail["rain"] = conditions.rain
        bayes_detail["rush"] = rush
        log.append(f"Fuzzy delay {delay:.1f} min. Bayes P(late) = {bayes_detail['posterior']:.4f}.")
        models = _try_models(log)
        # Step 7: Why cards - explanation panel (Joty, Part 2)
        enriched, explanations = self._decorate(
            prepared,
            tours,
            graph,
            depot,
            conditions,
            delay,
            bayes_detail,
            models,
            expert_traces,
            proofs,
            riders,
            slots,
            schedule.assignment,
        )
        plan = AgentPlan(
            orders=enriched,
            tour=summary,
            schedule=schedule,
            total_km=kilometres,
            fuzzy_delay_min=delay,
            utility=0.0,
            log=log,
            rider_tours=tours,
            explanations=explanations,
        )
        # Step 6: Utility U (Hamim, Part 3)
        plan.utility = utility(plan, weights_from_config(self.config))
        log.append(f"Utility U = {plan.utility:.3f}.")
        _save_run(plan)
        return plan

    def rescore(
        self,
        plan: AgentPlan,
        conditions: Conditions,
        graph: Graph | None = None,
        riders: list[Rider] | None = None,
        slots: list[str] | None = None,
    ) -> AgentPlan:
        """Rain, traffic, or the hour changed. Routes and the schedule stay."""
        graph = graph or self.graph
        # Rescore risk only: fuzzy + Bayes + ML (Hamim, Part 3), then Why cards (Joty)
        fuzzy = self.fuzzy.explain(conditions.traffic, conditions.hour)
        delay = float(fuzzy["delay"])
        rush = is_rush_hour(conditions.hour)
        bayes_detail = posterior_late(self.bayes_params, conditions.rain, rush)
        bayes_detail["rain"] = conditions.rain
        bayes_detail["rush"] = rush
        models = _try_models(plan.log)
        depot = self.config.get("depot", "Karwan Bazar")
        expert_traces = {
            order.order_id: _expert_trace(
                order,
                {order.area: order.distance_km or 0.0, order.order_id: order.distance_km or 0.0},
                self.rules,
            )
            for order in plan.orders
        }
        proofs = {order.order_id: [f"Vehicle stays {order.vehicle}."] for order in plan.orders}
        enriched, explanations = self._decorate(
            list(plan.orders),
            plan.rider_tours,
            graph,
            depot,
            conditions,
            delay,
            bayes_detail,
            models,
            expert_traces,
            proofs,
            riders or [],
            slots or [],
            plan.schedule.assignment,
        )
        # csp reasons need the rider list; the schedule itself did not change.
        new_plan = AgentPlan(
            orders=enriched,
            tour=plan.tour,
            schedule=plan.schedule,
            total_km=plan.total_km,
            fuzzy_delay_min=delay,
            utility=0.0,
            log=list(plan.log),
            rider_tours=plan.rider_tours,
            explanations=explanations,
        )
        new_plan.utility = utility(new_plan, weights_from_config(self.config))
        new_plan.log.append(
            f"Rescored only: fuzzy {delay:.1f} min, Bayes {bayes_detail['posterior']:.3f}, "
            f"U = {new_plan.utility:.3f}. Routes were not rebuilt."
        )
        return new_plan

    def reroute(
        self,
        plan: AgentPlan,
        graph: Graph,
        orders: list[Order],
        conditions: Conditions,
        depot: str,
    ) -> AgentPlan:
        """The map changed (a road was blocked). Rebuild tours, keep the schedule."""
        # Rebuild routes with TSP + A* (Taha, Part 1); keep Joty's CSP assignment
        tours = build_rider_tours(
            graph, depot, plan.orders, plan.schedule.assignment, self.config.get("ga", {})
        )
        if not tours:
            stops = _unique_stops(orders, depot)
            tours = {"(unassigned)": _one_tour(graph, depot, stops, self.config.get("ga", {}))}
        kilometres = total_km(tours)
        summary = _summary_tour(depot, tours, kilometres)
        updated = AgentPlan(
            orders=list(plan.orders),
            tour=summary,
            schedule=plan.schedule,
            total_km=kilometres,
            fuzzy_delay_min=plan.fuzzy_delay_min,
            utility=plan.utility,
            log=list(plan.log),
            rider_tours=tours,
            explanations=list(plan.explanations),
        )
        updated.log.append(
            "Rebuilt rider tours on the updated map. Priorities and the CSP were kept."
        )
        return self.rescore(updated, conditions, graph)

    def _decorate(
        self,
        prepared,
        tours,
        graph,
        depot,
        conditions,
        delay,
        bayes_detail,
        models,
        expert_traces,
        proofs,
        riders,
        slots,
        assignment,
    ):
        arrive = _arrival_by_area(graph, depot, tours)
        speed = float(self.config.get("speed_kmh", 20))
        tour_km = sum(tour.cost_km for tour in tours.values()) or 0.0
        rank = {"URGENT": 0, "HIGH": 1, "NORMAL": 2, "LOW": 3}
        enriched = []
        explanations = []
        rider_of = {}
        if assignment:
            rider_of = {order_id: pair[0] for order_id, pair in assignment.items()}
        for order in prepared:
            km_along = arrive.get(order.area, 0.0)
            share = delay * km_along / tour_km if tour_km else 0.0
            eta = km_along / speed * 60.0 + share
            features = {
                "distance": min(20.0, km_along if km_along else (order.distance_km or 0.0)),
                "traffic": float(conditions.traffic),
                "weather": 1 if conditions.rain else 0,
                "hour": int(conditions.hour),
                "rush": 1 if bayes_detail["rush"] else 0,
                "priority": 1 if order.priority in {"URGENT", "HIGH"} else 0,
                "late": 0,
            }
            p_nn = probability(models, "nn", features) if models and "nn" in models else None
            trace = [
                *order.trace,
                "Vehicle: " + " | ".join(proofs.get(order.order_id, [])[:2]),
                f"ETA {eta:.1f} min. Bayes {bayes_detail['posterior']:.3f}."
                + (f" Neural net {p_nn:.3f}." if p_nn is not None else ""),
            ]
            updated = replace(
                order,
                eta_min=eta,
                p_late_bayes=bayes_detail["posterior"],
                p_late_nn=p_nn,
                trace=trace,
            )
            csp_lines = csp_reasons(updated, riders, slots, assignment)
            explanations.append(
                explain_order(
                    updated,
                    expert_traces.get(order.order_id, []),
                    proofs.get(order.order_id, []),
                    fuzzy_fired=self.fuzzy.explain(conditions.traffic, conditions.hour)["fired"],
                    bayes=bayes_detail,
                    ml_probability=p_nn,
                    ml_features=features,
                    csp_lines=csp_lines,
                    rider_id=rider_of.get(order.order_id),
                )
            )
            enriched.append(updated)
        enriched.sort(key=lambda item: rank.get(item.priority or "NORMAL", 9))
        explanations.sort(key=lambda card: rank.get(card.get("priority") or "NORMAL", 9))
        return enriched, explanations


def _expert_trace(order: Order, depot_km: dict, rules) -> list[dict]:
    distance = depot_km.get(order.order_id, depot_km.get(order.area, order.distance_km or 0.0))
    facts: dict = {"type": order.type, "distance": distance}
    if order.express:
        facts["express"] = True
    if order.vip:
        facts["vip"] = True
    if order.fragile:
        facts["fragile"] = True
    _memory, trace = forward_chain(facts, rules, "salience")
    return trace


def _unique_stops(orders: list[Order], depot: str) -> list[str]:
    stops, seen = [], set()
    for order in orders:
        if order.area == depot or order.area in seen:
            continue
        seen.add(order.area)
        stops.append(order.area)
    return stops


def _one_tour(graph, depot, stops, ga_cfg) -> TourResult:
    if not stops:
        return empty_tour(depot, "no stops", 0.0)
    if len(stops) <= 8:
        return brute_force(graph, depot, stops)
    return nearest_neighbour(graph, depot, stops)


def _summary_tour(depot: str, tours: dict[str, TourResult], kilometres: float) -> TourResult:
    order = [stop for tour in tours.values() for stop in tour.order]
    full = [depot]
    for tour in tours.values():
        if len(tour.full_path) > 1:
            full.extend(tour.full_path[1:])
    return TourResult(
        order=order,
        cost_km=kilometres,
        full_path=full or [depot],
        runtime_ms=sum(tour.runtime_ms for tour in tours.values()),
        method="one tour per rider",
    )


def _arrival_by_area(graph: Graph, depot: str, tours: dict[str, TourResult]) -> dict[str, float]:
    """How far the assigned rider has ridden when they reach each stop."""
    arrive: dict[str, float] = {}
    for tour in tours.values():
        if not tour.order:
            continue
        sequence = [depot, *tour.order, depot]
        cumulative = 0.0
        for left, right in zip(sequence, sequence[1:]):
            if left not in graph.adj or right not in graph.adj:
                continue
            leg = astar(graph, left, right)  # shortest road leg (Taha, Part 1)
            if not leg.found:
                continue
            cumulative += leg.cost_km
            if right != depot:
                arrive[right] = round1(cumulative)
    return arrive


def _try_models(log: list[str]):
    try:
        return load_models()
    except Exception as exc:
        log.append(f"Warning: neural net unavailable ({exc}). Using Bayes only.")
        return None


def _save_run(plan: AgentPlan) -> None:
    """Write results/run_YYYYMMDD_HHMMSS.json. Failure is recorded, not raised."""
    try:
        folder = project_root() / "results"
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        payload = asdict(plan)
        (folder / f"run_{stamp}.json").write_text(
            json.dumps(payload, indent=2, default=str), encoding="utf-8"
        )
    except OSError as exc:
        plan.log.append(f"Could not save the run file: {exc}")

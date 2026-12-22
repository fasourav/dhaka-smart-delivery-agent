# ------------------------------------------------------------
# Owner: Hamim (Part 3 - Uncertainty, Learning, Utility, Game Search & Chat)
# File: modules/chat/parser.py - Offline manager chat parser
# Reads the finished plan from Fardin's controller
# ------------------------------------------------------------

"""Offline manager chat. No language model and no API key.

The box matches a handful of sentence patterns and turns them into agent
actions. Anything else gets the same help reply, so the behaviour is
deterministic: the same sentence always does the same thing.
"""

from __future__ import annotations

import re

from agent.models import Conditions, Order

HELP = (
    "I can do a few things, typed in plain English:\n"
    "- add an urgent medicine order to Banani\n"
    "- block road Mohakhali to Gulshan 1\n"
    "- block Mohakhali to Banani\n"
    "- it is raining\n"
    "- it stopped raining\n"
    "- traffic is 80\n"
    "- why is o1 urgent?\n"
    "- show rider 2 route\n"
    "- show Rahim route"
)

_ADD = re.compile(
    r"^add (?:an? )?(?:(urgent) )?([a-z]+) order to ([a-z0-9 ]+)$",
    re.IGNORECASE,
)
_BLOCK = re.compile(r"^block (?:road )?(.+?) to (.+)$", re.IGNORECASE)
_WHY = re.compile(r"^why is ([a-z0-9_-]+)\b", re.IGNORECASE)
_SHOW = re.compile(r"^show (.+?) route$", re.IGNORECASE)
_TRAFFIC = re.compile(r"^traffic(?: is)? (\d+)$", re.IGNORECASE)


def parse_command(text: str) -> dict | None:
    """Return a command dict, or None when the sentence is not recognised."""
    sentence = " ".join(text.strip().split())
    if not sentence:
        return {"kind": "help"}
    lowered = sentence.lower()
    if lowered in {"help", "?", "what can you do"}:
        return {"kind": "help"}
    if lowered in {"it is raining", "it's raining", "rain"}:
        return {"kind": "conditions", "rain": True}
    if lowered in {"it stopped raining", "it is not raining", "stop raining", "no rain"}:
        return {"kind": "conditions", "rain": False}
    match = _TRAFFIC.match(sentence)
    if match:
        return {"kind": "conditions", "traffic": int(match.group(1))}
    match = _ADD.match(sentence)
    if match:
        urgent, kind, area = match.group(1), match.group(2), match.group(3).strip()
        return {
            "kind": "new_order",
            "urgent": bool(urgent),
            "type": kind.lower(),
            "area": _title_area(area),
        }
    match = _BLOCK.match(sentence)
    if match:
        return {
            "kind": "block_road",
            "start": _title_area(match.group(1)),
            "end": _title_area(match.group(2)),
        }
    match = _WHY.match(sentence)
    if match:
        return {"kind": "why", "order_id": match.group(1)}
    match = _SHOW.match(sentence)
    if match:
        return {"kind": "show_route", "who": match.group(1).strip()}
    return None


def apply_chat(
    text: str, state: dict, agent, riders: list, slots: list, depot: str = "Karwan Bazar"
) -> tuple[str, dict]:
    """Interpret one sentence and, when it is an action, re-plan. Returns (reply, state)."""
    from modules.replan.replan import PlanEvent, replan, without_edge

    reply, state = reply_to(text, state)
    pending = state.get("pending") or {}
    kind = pending.get("kind")
    plan = state.get("plan")
    if kind == "why":
        return describe_why(plan, pending["order_id"]), state
    if kind == "show_route":
        return describe_route(plan, pending["who"], riders), state
    if kind not in {"conditions", "new_order", "block_road"} or plan is None:
        return reply, state
    graph = state.get("graph") or agent.graph
    orders = list(state.get("orders") or [])
    conditions = state["conditions"]
    if kind == "new_order":
        # reply_to already appended the order. replan appends it again, so pass the previous list.
        previous = orders[:-1]
        event = PlanEvent("new_order", {"order": pending["order"]})
        result = replan(agent, plan, previous, riders, slots, conditions, event, depot, graph)
        state = {**state, "plan": result.plan, "orders": orders}
    elif kind == "conditions":
        event = PlanEvent(
            "conditions",
            {"rain": conditions.rain, "traffic": conditions.traffic, "hour": conditions.hour},
        )
        result = replan(agent, plan, orders, riders, slots, conditions, event, depot, graph)
        state = {**state, "plan": result.plan}
    elif kind == "block_road":
        event = PlanEvent("block_road", {"start": pending["start"], "end": pending["end"]})
        result = replan(agent, plan, orders, riders, slots, conditions, event, depot, graph)
        state = {
            **state,
            "plan": result.plan,
            "graph": without_edge(graph, pending["start"], pending["end"]),
        }
    else:
        return reply, state
    extra = "\n".join(result.changes)
    return reply + "\n" + extra, state


def reply_to(text: str, state: dict) -> tuple[str, dict]:
    """Apply one sentence to a small state dict. Returns (reply, new state).

    `state` keys: orders, conditions, blocked, unavailable, riders, plan, areas.
    The plan itself is filled in by the caller when an action needs the agent.
    This function only interprets the sentence and records the request.
    """
    command = parse_command(text)
    if command is None:
        return "I didn't understand that.\n" + HELP, {**state, "pending": None}
    kind = command["kind"]
    if kind == "help":
        return HELP, {**state, "pending": None}
    areas = state.get("areas") or []
    if kind == "conditions":
        conditions: Conditions = state["conditions"]
        updated = Conditions(
            traffic=float(command.get("traffic", conditions.traffic)),
            hour=conditions.hour,
            rain=bool(command["rain"]) if "rain" in command else conditions.rain,
        )
        if not 0 <= updated.traffic <= 100:
            return "Traffic has to be a number from 0 to 100.", state
        state = {**state, "conditions": updated, "pending": command}
        if "traffic" in command:
            return (
                f"Traffic is now {int(updated.traffic)}%. I will rescore delay and lateness, not the routes.",
                state,
            )
        if updated.rain:
            return (
                "Noted: it is raining. I will rescore Bayes and the fuzzy delay. The routes stay put.",
                state,
            )
        return "Noted: the rain has stopped. I will rescore the risk numbers only.", state
    if kind == "new_order":
        area = _match_area(command["area"], areas)
        if area is None:
            return (
                f"I don't know an area called {command['area']}. Known areas include Banani, Uttara, Dhanmondi.",
                state,
            )
        order = Order(
            order_id=_next_id(state.get("orders") or []),
            area=area,
            type=command["type"],
            express=bool(command["urgent"]),
            window=(0, 2),
        )
        state = {
            **state,
            "orders": [*(state.get("orders") or []), order],
            "pending": {**command, "order": order},
        }
        urgent = "urgent " if order.express else ""
        return (
            f"Added {urgent}{order.type} order {order.order_id} to {area}. "
            "I will set its priority, pick a vehicle, and fit it into a rider's tour.",
            state,
        )
    if kind == "block_road":
        start = _match_area(command["start"], areas)
        end = _match_area(command["end"], areas)
        if start is None or end is None:
            return (
                "Name both ends of the road the way they appear on the map, for example Mohakhali to Gulshan 1.",
                state,
            )
        blocked = [*(state.get("blocked") or []), (start, end)]
        state = {**state, "blocked": blocked, "pending": {**command, "start": start, "end": end}}
        return (
            f"Blocked {start} — {end}. I will recompute shortest paths and the rider tours.",
            state,
        )
    if kind == "why":
        state = {**state, "pending": command}
        return f"Looking up why {command['order_id']} was decided the way it was.", state
    if kind == "show_route":
        state = {**state, "pending": command}
        return f"Showing the route for {command['who']}.", state
    return HELP, state


def describe_why(plan, order_id: str) -> str:
    """Text for 'why is o1 urgent?' from the plan's explanation cards."""
    if plan is None:
        return "There is no plan yet. Run the agent first."
    target = order_id.lower()
    for card in plan.explanations:
        if str(card.get("order_id", "")).lower() == target:
            rules = ", ".join(card.get("expert_rules") or []) or "no rule"
            return (
                f"{card['order_id']} is {card.get('priority')}. "
                f"Expert rules that fired: {rules}. "
                f"Vehicle: {card.get('vehicle')}."
            )
    known = ", ".join(card.get("order_id", "") for card in plan.explanations)
    return f"I can't find {order_id}. Orders in this plan: {known or 'none'}."


def describe_route(plan, who: str, riders: list) -> str:
    """Text for 'show rider 2 route' or 'show Rahim route'."""
    if plan is None or not plan.rider_tours:
        return "No rider tours yet."
    name = _resolve_rider(who, riders, list(plan.rider_tours))
    if name is None:
        have = ", ".join(plan.rider_tours) or "none"
        return f"I can't tell which rider you mean. Tours I have: {have}."
    tour = plan.rider_tours.get(name)
    if tour is None:
        return f"{name} has no stops in this plan."
    path = " → ".join(tour.full_path)
    return f"{name}: {tour.cost_km:.1f} km. {path}"


def _title_area(text: str) -> str:
    cleaned = " ".join(text.strip().split())
    parts = []
    for word in cleaned.split(" "):
        if word.isdigit():
            parts.append(word)
        else:
            parts.append(word[:1].upper() + word[1:].lower() if word else word)
    return " ".join(parts)


def _match_area(text: str, areas: list[str]) -> str | None:
    wanted = text.strip().lower()
    for area in areas:
        if area.lower() == wanted:
            return area
    return None


def _next_id(orders: list[Order]) -> str:
    numbers = []
    for order in orders:
        if order.order_id.startswith("o") and order.order_id[1:].isdigit():
            numbers.append(int(order.order_id[1:]))
    nxt = (max(numbers) if numbers else 0) + 1
    return f"o{nxt}"


def _resolve_rider(who: str, riders: list, tour_names: list[str]) -> str | None:
    text = who.strip().lower()
    if text.isdigit() or (text.startswith("rider ") and text.split()[-1].isdigit()):
        index = int(text.split()[-1]) - 1
        ordered = [rider.rider_id for rider in riders]
        if 0 <= index < len(ordered):
            return ordered[index]
        return None
    for rider in riders:
        if rider.rider_id.lower() == text:
            return rider.rider_id
    for name in tour_names:
        if name.lower() == text:
            return name
    return None

# ------------------------------------------------------------
# Owner: Joty (Part 2 - Scheduling, Logic, Priority Rules & Live Editing)
# File: modules/expert/priority_rules.py - Forward-chaining expert system for order priority
# ------------------------------------------------------------

"""M07. Forward-chaining expert system for order priority.

Working memory starts with the facts we know (type, distance, express, ...).
Each cycle:
  1. Match: which rules have all their IF conditions true, have not fired yet,
     and would actually add something new?
  2. Conflict resolution: if several rules match, pick one.
  3. Act: write the THEN facts into working memory.

A rule fires at most once (refraction). Priority rules also require
"priority is not set yet", so the first priority rule to fire decides.

Strategies (same as the prototype):
  salience:     highest importance first, then more conditions
  specificity:  more conditions first, then higher salience
  recency:      the rule that uses the most recently added fact, then salience
  order:        the order of the rules in the file

Textbook: Russell and Norvig, AIMA, forward chaining; Negnevitsky on expert systems.
The food-at-12 km example is the one to demo: salience says HIGH, specificity says NORMAL.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace

from agent.models import Order
from modules.paths import resolve_path

_COMPARE = re.compile(r"^(\w+)\s*(>=|<=|>|<|=)\s*(.+)$")


@dataclass
class Rule:
    id: str
    name: str
    conditions: list[str]
    then: dict
    salience: int


def load_rules(path: str = "data/expert_rules.json") -> list[Rule]:
    """Read the 11 IF-THEN rules. The JSON file is the source of truth."""
    file_path = resolve_path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Cannot find expert rules: {path}")
    raw = json.loads(file_path.read_text(encoding="utf-8"))
    rules = []
    for item in raw:
        rules.append(
            Rule(
                id=item["id"],
                name=item["name"],
                conditions=list(item["if"]),
                then=dict(item["then"]),
                salience=int(item["salience"]),
            )
        )
    return rules


def condition_holds(condition: str, memory: dict) -> bool:
    """One IF test. '!priority' means priority has not been set (or is missing)."""
    comparison = _COMPARE.match(condition)
    if comparison:
        key, operator, raw_value = comparison.group(1), comparison.group(2), comparison.group(3)
        if key not in memory:
            return False
        current = memory[key]
        if operator == "=":
            return str(current) == raw_value
        number = float(raw_value)
        value = float(current)
        if operator == ">":
            return value > number
        if operator == "<":
            return value < number
        if operator == ">=":
            return value >= number
        if operator == "<=":
            return value <= number
    if condition.startswith("!"):
        return not memory.get(condition[1:])
    return bool(memory.get(condition))


def forward_chain(
    facts: dict, rules: list[Rule], strategy: str = "salience"
) -> tuple[dict, list[dict]]:
    """Run the recognise-act cycle. Returns (final memory, cycle trace)."""
    if strategy not in {"salience", "specificity", "recency", "order"}:
        raise ValueError(
            "strategy must be salience, specificity, recency or order, " f"not {strategy!r}"
        )
    memory = dict(facts)
    fired: set[str] = set()
    trace: list[dict] = []
    # added[fact] = the cycle number when that fact was written. Used by recency.
    added: dict[str, int] = {}
    cycle = 0
    while cycle < 50:
        cycle += 1
        conflict: list[Rule] = []
        for rule in rules:
            if rule.id in fired:
                continue
            if not all(condition_holds(item, memory) for item in rule.conditions):
                continue
            if not any(memory.get(key) != value for key, value in rule.then.items()):
                continue
            conflict.append(rule)
        if not conflict:
            break

        def specificity(rule: Rule) -> int:
            return len(rule.conditions)

        def recency(rule: Rule) -> int:
            scores = []
            for condition in rule.conditions:
                text = condition[1:] if condition.startswith("!") else condition
                key = re.split(r"[=<>]", text)[0]
                scores.append(added.get(key, 0))
            return max(scores) if scores else 0

        if strategy == "salience":
            conflict.sort(key=lambda rule: (-rule.salience, -specificity(rule)))
        elif strategy == "specificity":
            conflict.sort(key=lambda rule: (-specificity(rule), -rule.salience))
        elif strategy == "recency":
            conflict.sort(key=lambda rule: (-recency(rule), -rule.salience))
        # 'order' keeps the file order. Python's sort is stable, and so is the
        # filter above, which walks the rule list from top to bottom.

        chosen = conflict[0]
        fired.add(chosen.id)
        for key, value in chosen.then.items():
            memory[key] = value
            added[key] = cycle
        trace.append(
            {
                "cycle": cycle,
                "conflict_set": [rule.id for rule in conflict],
                "chosen": chosen.id,
                "name": chosen.name,
                "adds": dict(chosen.then),
            }
        )
    return memory, trace


_RANK = {"URGENT": 0, "HIGH": 1, "NORMAL": 2, "LOW": 3}


def prioritise(orders: list[Order], depot_km: dict[str, float], rules: list[Rule]) -> list[Order]:
    """Set each order's priority with the salience strategy. Most urgent first."""
    ranked: list[Order] = []
    for order in orders:
        distance = depot_km.get(order.order_id, depot_km.get(order.area, order.distance_km or 0.0))
        facts: dict = {"type": order.type, "distance": distance}
        if order.express:
            facts["express"] = True
        if order.vip:
            facts["vip"] = True
        if order.fragile:
            facts["fragile"] = True
        memory, trace = forward_chain(facts, rules, "salience")
        explanation = "Expert system: " + " -> ".join(
            f"{step['chosen']} ({step['name']})" for step in trace
        )
        ranked.append(
            replace(
                order,
                priority=memory.get("priority", "NORMAL"),
                distance_km=float(distance),
                trace=[*order.trace, explanation],
            )
        )
    ranked.sort(key=lambda order: _RANK.get(order.priority or "NORMAL", 9))
    return ranked

# ------------------------------------------------------------
# Owner: Joty (Part 2 - Scheduling, Logic, Priority Rules & Live Editing)
# File: modules/explain/why.py - Build the Why? card for one order
# Collects traces from Joty, Taha, and Hamim modules
# ------------------------------------------------------------

"""Build the 'Why?' card for one order from pieces the other modules already computed.

Nothing here re-decides the plan. It only writes down the reason for a decision
that has already been made.
"""

from __future__ import annotations

from agent.models import Order, Rider


def csp_reasons(
    order: Order,
    riders: list[Rider],
    slots: list[str],
    assignment: dict | None,
) -> list[str]:
    """The constraints that decided this order's rider and slot."""
    reasons = [
        f"The delivery window only allows slots {order.window[0]} to {order.window[1]} "
        f"({_slot_span(slots, order.window)}).",
        f"The area {order.area} is in the {order.zone or 'unknown'} zone, "
        "so the rider must cover that zone.",
    ]
    if order.vehicle == "car":
        reasons.append("The order needs a car, so bike riders were removed from the domain.")
    else:
        reasons.append("A bike is allowed, so both bike and car riders stayed in the domain.")
    chosen = None if not assignment else assignment.get(order.order_id)
    if chosen is None:
        reasons.append("No rider had a free slot that satisfied every constraint.")
        return reasons
    rider_id, slot = chosen
    rider = next((item for item in riders if item.rider_id == rider_id), None)
    slot_name = slots[slot] if 0 <= slot < len(slots) else str(slot)
    if rider is not None:
        cap = (
            f"at most {rider.max_items} items in the shift"
            if rider.max_items is not None
            else "no extra shift cap"
        )
        reasons.append(
            f"Assigned {rider_id} ({rider.vehicle}, capacity {rider.capacity} per slot, "
            f"{cap}, shift {rider.shift_start}:00–{rider.shift_end}:00, "
            f"zones {', '.join(rider.zones)}) at {slot_name}. "
            "That slot is inside the shift and still had room."
        )
    else:
        reasons.append(f"Assigned {rider_id} at {slot_name}.")
    return reasons


def explain_order(
    order: Order,
    expert_trace: list[dict],
    prolog_lines: list[str],
    fuzzy_fired: list[dict],
    bayes: dict,
    ml_probability: float | None,
    ml_features: dict,
    csp_lines: list[str],
    rider_id: str | None,
) -> dict:
    """One dictionary the Why panel can print without knowing the algorithms."""
    return {
        "order_id": order.order_id,
        "priority": order.priority,
        "expert_rules": [
            f"{step['chosen']} {step['name']}" for step in expert_trace if "chosen" in step
        ],
        "vehicle": order.vehicle,
        "cold_box": order.cold_box,
        "prolog": prolog_lines[:8],
        "fuzzy_rules": [
            {
                "if": f"traffic is {rule['traffic']} and time is {rule['time']}",
                "then": rule["out"],
                "strength": round(float(rule["strength"]), 2),
            }
            for rule in fuzzy_fired
            if rule.get("strength", 0) > 0
        ],
        "bayes": {
            "rain": bayes.get("rain"),
            "rush": bayes.get("rush"),
            "posterior": bayes.get("posterior"),
            "numerator": bayes.get("numerator"),
            "evidence": bayes.get("evidence"),
        },
        "ml": {"p_late": ml_probability, "features": ml_features},
        "csp": csp_lines,
        "rider": rider_id,
    }


def _slot_span(slots: list[str], window: tuple[int, int]) -> str:
    names = []
    for index in range(window[0], window[1] + 1):
        if 0 <= index < len(slots):
            names.append(slots[index])
    return ", ".join(names) if names else "none"

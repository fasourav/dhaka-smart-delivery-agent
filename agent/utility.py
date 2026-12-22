# ------------------------------------------------------------
# Owner: Hamim (Part 3 - Uncertainty, Learning, Utility, Game Search & Chat)
# File: agent/utility.py - Utility U for the whole plan
# Reads the finished plan from Fardin's controller types
# ------------------------------------------------------------

"""M12. The utility function that makes this a utility-based agent.

    U = sum over orders of  weight(priority) * (1 - P(late))  -  km_weight * total_km

Weights: URGENT 4, HIGH 3, NORMAL 2, LOW 1, and 0.5 per km.
P(late) is the average of the Bayes probability and the neural-network
probability when both exist (that is what the UI prototype does). If only one
of them is available, that one is used.

Higher U is better. A plan that delivers important orders on time scores more.
Extra kilometres (time, fuel, cost) score less.
"""

from __future__ import annotations

from agent.models import AgentPlan, Order


def late_probability(order: Order) -> float:
    """The P(late) used inside U. Average of Bayes and the neural net when both exist."""
    values = [value for value in (order.p_late_bayes, order.p_late_nn) if value is not None]
    if not values:
        return 0.0
    return sum(values) / len(values)


def utility(plan: AgentPlan, weights: dict) -> float:
    """Score one complete plan. `weights` maps priority names, plus 'km' for the per-km penalty."""
    km_weight = float(weights.get("km", 0.5))
    total = 0.0
    for order in plan.orders:
        if not order.priority:
            continue
        total += float(weights[order.priority]) * (1.0 - late_probability(order))
    total -= km_weight * float(plan.total_km)
    return total


def weights_from_config(config: dict) -> dict:
    """Flatten config.yaml's utility section into the dict utility() expects."""
    section = config.get("utility", {})
    weights = dict(section.get("weights", {"URGENT": 4, "HIGH": 3, "NORMAL": 2, "LOW": 1}))
    weights["km"] = float(section.get("km_weight", 0.5))
    return weights

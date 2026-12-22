# ------------------------------------------------------------
# Owner: Hamim (Part 3 - Uncertainty, Learning, Utility, Game Search & Chat)
# File: modules/plan/summary.py - Dashboard and what-if numbers
# Summarises Fardin's AgentPlan for the dashboard
# ------------------------------------------------------------

"""Small numbers for the dashboard and the what-if panel.

These read a plan that already exists. They do not re-run the agent.
"""

from __future__ import annotations

from agent.models import AgentPlan

PRIORITY_COLOUR = {
    "URGENT": "#dc2626",
    "HIGH": "#ea580c",
    "NORMAL": "#64748b",
    "LOW": "#94a3b8",
}
PRIORITY_MARK = {"URGENT": "🔴", "HIGH": "🟠", "NORMAL": "⚪", "LOW": "⚫"}
VEHICLE_MARK = {"bike": "🚲", "car": "🚗"}


def priority_mark(priority: str | None) -> str:
    return PRIORITY_MARK.get(priority or "", "⚪")


def vehicle_mark(vehicle: str | None) -> str:
    if not vehicle:
        return ""
    icon = VEHICLE_MARK.get(vehicle, "")
    return f"{icon} {vehicle}".strip()


def on_time_percent(plan: AgentPlan) -> float:
    """Mean chance of being on time, as a percent. The neural net wins over Bayes."""
    chances = []
    for order in plan.orders:
        late = order.p_late_nn if order.p_late_nn is not None else order.p_late_bayes
        if late is None:
            continue
        chances.append(1.0 - float(late))
    if not chances:
        return 0.0
    return 100.0 * sum(chances) / len(chances)


def mean_late(plan: AgentPlan) -> float:
    """Mean P(late). Same source rule as on_time_percent."""
    return max(0.0, 1.0 - on_time_percent(plan) / 100.0)


def dashboard_numbers(plan: AgentPlan) -> dict:
    """The four cards at the top of Agent Run, plus delay and utility."""
    urgent = sum(1 for order in plan.orders if order.priority == "URGENT")
    busy = sum(1 for tour in plan.rider_tours.values() if tour.order)
    return {
        "total_km": float(plan.total_km),
        "on_time_pct": round(on_time_percent(plan), 1),
        "urgent": urgent,
        "riders_busy": busy,
        "delay_min": round(float(plan.fuzzy_delay_min), 2),
        "utility": round(float(plan.utility), 2),
        "mean_p_late": round(mean_late(plan), 3),
        "route": list(plan.tour.full_path),
    }


def what_if(current: AgentPlan, baseline: AgentPlan) -> dict:
    """How the current plan differs from the baseline plan."""
    now = dashboard_numbers(current)
    base = dashboard_numbers(baseline)
    return {
        "km": now["total_km"],
        "km_delta": round(now["total_km"] - base["total_km"], 1),
        "on_time_pct": now["on_time_pct"],
        "on_time_delta": round(now["on_time_pct"] - base["on_time_pct"], 1),
        "urgent": now["urgent"],
        "urgent_delta": now["urgent"] - base["urgent"],
        "riders_busy": now["riders_busy"],
        "riders_delta": now["riders_busy"] - base["riders_busy"],
        "delay_min": now["delay_min"],
        "delay_delta": round(now["delay_min"] - base["delay_min"], 2),
        "utility": now["utility"],
        "utility_delta": round(now["utility"] - base["utility"], 2),
        "mean_p_late": now["mean_p_late"],
        "late_delta": round(now["mean_p_late"] - base["mean_p_late"], 3),
        "route_same": now["route"] == base["route"],
    }

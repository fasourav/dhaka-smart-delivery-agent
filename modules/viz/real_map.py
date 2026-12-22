# ------------------------------------------------------------
# Owner: Taha (Part 1 - Map, Search, Routing & Launching)
# File: modules/viz/real_map.py - OpenStreetMap view with one colour per rider
# ------------------------------------------------------------

"""A real Dhaka map (OpenStreetMap tiles) with one colour per rider.

folium draws the tiles. The page passes the returned map to streamlit-folium.
This file does not import Streamlit, so tests can build the map without a browser.

Area dots are coloured by the most urgent order there. Click a dot for the
orders, the rider, the ETA, and a one-line why. Route lines stay one colour
per rider.
"""

from __future__ import annotations

import folium

from agent.models import AgentPlan, Graph, TourResult
from modules.plan.summary import PRIORITY_COLOUR, priority_mark, vehicle_mark

# Fixed colours so Rahim is always blue, and so on, in rider-name order.
COLOURS = ["#2563eb", "#dc2626", "#059669", "#d97706", "#7c3aed", "#0891b2"]
_RANK = {"URGENT": 0, "HIGH": 1, "NORMAL": 2, "LOW": 3}


def area_briefs(plan: AgentPlan, slots: list[str]) -> dict[str, dict]:
    """area -> colour, priority, and the HTML shown when the dot is clicked."""
    assignment = plan.schedule.assignment or {}
    cards = {card.get("order_id"): card for card in plan.explanations}
    grouped: dict[str, list] = {}
    for order in plan.orders:
        grouped.setdefault(order.area, []).append(order)
    briefs: dict[str, dict] = {}
    for area, orders in grouped.items():
        top = min(orders, key=lambda order: _RANK.get(order.priority or "NORMAL", 9))
        lines = []
        for order in orders:
            rider = "unassigned"
            if order.order_id in assignment:
                rider_id, slot = assignment[order.order_id]
                slot_name = slots[slot] if 0 <= slot < len(slots) else str(slot)
                rider = f"{rider_id} @ {slot_name}"
            eta = "n/a" if order.eta_min is None else f"{order.eta_min:.0f} min"
            rules = ", ".join((cards.get(order.order_id) or {}).get("expert_rules") or [])
            why = rules or "no expert rule recorded"
            lines.append(
                f"<b>{order.order_id}</b> {priority_mark(order.priority)} {order.priority or ''} "
                f"{vehicle_mark(order.vehicle)}<br>"
                f"Rider: {rider}. ETA: {eta}.<br>Why: {why}."
            )
        briefs[area] = {
            "colour": PRIORITY_COLOUR.get(top.priority or "", "#64748b"),
            "priority": top.priority,
            "html": f"<b>{area}</b><br>" + "<br><br>".join(lines),
        }
    return briefs


def dhaka_map(
    graph: Graph,
    rider_tours: dict[str, TourResult] | None = None,
    depot: str = "Karwan Bazar",
    briefs: dict[str, dict] | None = None,
    blocked: list[tuple[str, str]] | None = None,
) -> folium.Map:
    """Areas as dots, each rider's road path as a coloured line."""
    rider_tours = rider_tours or {}
    briefs = briefs or {}
    blocked = blocked or []
    centre = graph.latlon.get(depot, (23.78, 90.40))
    fmap = folium.Map(location=[centre[0], centre[1]], zoom_start=12, tiles="OpenStreetMap")
    for name, (lat, lon) in graph.latlon.items():
        brief = briefs.get(name) or {}
        colour = brief.get("colour") or "#64748b"
        marker = folium.CircleMarker(
            location=[lat, lon],
            radius=8 if name == depot else 6,
            color=colour,
            fill=True,
            fill_color=colour,
            fill_opacity=0.9,
            tooltip=name,
        )
        if brief.get("html"):
            marker.add_child(folium.Popup(brief["html"], max_width=320))
        marker.add_to(fmap)
    for index, (rider_id, tour) in enumerate(rider_tours.items()):
        colour = COLOURS[index % len(COLOURS)]
        points = []
        for name in tour.full_path:
            if name in graph.latlon:
                lat, lon = graph.latlon[name]
                points.append([lat, lon])
        if len(points) >= 2:
            folium.PolyLine(
                points,
                color=colour,
                weight=5,
                opacity=0.85,
                tooltip=f"{rider_id}: {tour.cost_km:.1f} km",
            ).add_to(fmap)
    for start, end in blocked:
        if start not in graph.latlon or end not in graph.latlon:
            continue
        lat1, lon1 = graph.latlon[start]
        lat2, lon2 = graph.latlon[end]
        folium.PolyLine(
            [[lat1, lon1], [lat2, lon2]],
            color="#dc2626",
            weight=4,
            opacity=0.9,
            dash_array="8 8",
            tooltip=f"Blocked: {start} ↔ {end}",
        ).add_to(fmap)
    return fmap

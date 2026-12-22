# ------------------------------------------------------------
# Owner: Joty (Part 2 - Scheduling, Logic, Priority Rules & Live Editing)
# File: modules/live/state.py - Live order, rider, and blocked-road helpers
# Uses Taha's map distances when roads are blocked
# ------------------------------------------------------------

"""Helpers for the live Agent Run demo.

The Streamlit page keeps orders, riders, and blocked roads in session state.
These functions copy the CSV defaults, validate edits, and build a filtered
graph. They do not import Streamlit, so tests can call them directly.
"""

from __future__ import annotations

import math
from copy import deepcopy
from typing import Any, Iterable

from agent.models import Graph, Order, Rider
from modules.graph.map_graph import shortest_distances
from modules.replan.replan import without_edge

DEMO_TRAFFIC = 55
DEMO_HOUR = 11
DEMO_RAIN = True
DEMO_DEPOT = "Karwan Bazar"

ORDER_TYPES = ("medicine", "food", "document", "electronics", "parcel")
VEHICLES = ("bike", "car")
ZONES = ("North", "Central", "South")
SLOT_COUNT = 4


def clone_orders(orders: Iterable[Order]) -> list[Order]:
    """Independent copies so a live edit cannot mutate the cached CSV load."""
    return deepcopy(list(orders))


def clone_riders(riders: Iterable[Rider]) -> list[Rider]:
    return deepcopy(list(riders))


def next_order_id(orders: Iterable[Order]) -> str:
    """Next id in the o1, o2, ... series, skipping any custom ids."""
    numbers = []
    for order in orders:
        if order.order_id.startswith("o") and order.order_id[1:].isdigit():
            numbers.append(int(order.order_id[1:]))
    return f"o{(max(numbers) if numbers else 0) + 1}"


def road_pair(start: str, end: str) -> tuple[str, str]:
    """Canonical undirected pair so Mohakhali-Banani matches Banani-Mohakhali."""
    left, right = sorted((start.strip(), end.strip()))
    return left, right


def road_label(start: str, end: str) -> str:
    left, right = road_pair(start, end)
    return f"{left} ↔ {right}"


def parse_road_label(label: str) -> tuple[str, str] | None:
    raw = str(label).strip()
    if not raw:
        return None
    for sep in ("↔", "—", "–"):
        if sep in raw:
            start, end = raw.split(sep, 1)
            start, end = start.strip(), end.strip()
            if start and end:
                return road_pair(start, end)
    lowered = " ".join(raw.split())
    marker = " to "
    index = lowered.lower().find(marker)
    if index != -1:
        start, end = lowered[:index].strip(), lowered[index + len(marker) :].strip()
        if start and end:
            return road_pair(start, end)
    return None


def list_roads(graph: Graph) -> list[tuple[str, str]]:
    seen: set[tuple[str, str]] = set()
    roads: list[tuple[str, str]] = []
    for start, neighbours in graph.adj.items():
        for end, _km in neighbours:
            key = road_pair(start, end)
            if key not in seen:
                seen.add(key)
                roads.append(key)
    roads.sort()
    return roads


def list_road_labels(graph: Graph) -> list[str]:
    return [road_label(start, end) for start, end in list_roads(graph)]


def graph_with_blocked_roads(graph: Graph, blocked: Iterable[tuple[str, str] | str]) -> Graph:
    """A copy of the graph with every blocked undirected road removed."""
    filtered = graph
    seen: set[tuple[str, str]] = set()
    for item in blocked:
        pair = parse_road_label(item) if isinstance(item, str) else road_pair(item[0], item[1])
        if pair is None or pair in seen:
            continue
        seen.add(pair)
        filtered = without_edge(filtered, pair[0], pair[1])
    return filtered


def reachable_areas(graph: Graph, depot: str) -> set[str]:
    """Areas still connected to the depot after roads have been blocked."""
    if depot not in graph.adj:
        raise KeyError(f"Unknown depot: {depot}")
    seen: set[str] = set()
    stack = [depot]
    while stack:
        node = stack.pop()
        if node in seen:
            continue
        seen.add(node)
        for neighbour, _km in graph.adj[node]:
            if neighbour not in seen:
                stack.append(neighbour)
    return seen


def unreachable_areas(graph: Graph, depot: str, areas: Iterable[str] | None = None) -> list[str]:
    reachable = reachable_areas(graph, depot)
    names = list(areas) if areas is not None else list(graph.adj)
    missing = sorted({name for name in names if name not in reachable})
    return missing


def split_reachable_orders(
    graph: Graph, depot: str, orders: Iterable[Order]
) -> tuple[list[Order], list[Order]]:
    """Orders the depot can still reach, and orders whose area is cut off."""
    reachable = reachable_areas(graph, depot)
    kept: list[Order] = []
    skipped: list[Order] = []
    for order in orders:
        if order.area in reachable:
            kept.append(order)
        else:
            skipped.append(order)
    return kept, skipped


def orders_from_key(key: tuple) -> list[Order]:
    return [
        Order(
            order_id=row[0],
            area=row[1],
            type=row[2],
            fragile=bool(row[3]),
            heavy=bool(row[4]),
            bulky=bool(row[5]),
            express=bool(row[6]),
            vip=bool(row[7]),
            window=(int(row[8]), int(row[9])),
        )
        for row in key
    ]


def riders_from_key(key: tuple) -> list[Rider]:
    return [
        Rider(
            rider_id=row[0],
            vehicle=row[1],
            capacity=int(row[2]),
            zones=list(row[3]),
            max_items=row[4],
            shift_start=int(row[5]),
            shift_end=int(row[6]),
        )
        for row in key
    ]


def orders_key(orders: Iterable[Order]) -> tuple:
    return tuple(
        (
            order.order_id,
            order.area,
            order.type,
            bool(order.fragile),
            bool(order.heavy),
            bool(order.bulky),
            bool(order.express),
            bool(order.vip),
            int(order.window[0]),
            int(order.window[1]),
        )
        for order in orders
    )


def riders_key(riders: Iterable[Rider]) -> tuple:
    return tuple(
        (
            rider.rider_id,
            rider.vehicle,
            int(rider.capacity),
            tuple(rider.zones),
            None if rider.max_items is None else int(rider.max_items),
            int(rider.shift_start),
            int(rider.shift_end),
        )
        for rider in riders
    )


def blocked_key(blocked: Iterable[tuple[str, str] | str]) -> tuple[tuple[str, str], ...]:
    pairs = []
    for item in blocked:
        pair = parse_road_label(item) if isinstance(item, str) else road_pair(item[0], item[1])
        if pair is not None:
            pairs.append(pair)
    return tuple(sorted(set(pairs)))


def active_riders(riders: Iterable[Rider], inactive_ids: Iterable[str]) -> list[Rider]:
    blocked = {str(name) for name in inactive_ids}
    return [rider for rider in riders if rider.rider_id not in blocked]


def _blank(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    return str(value).strip() == ""


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if _blank(value):
        return False
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


def _as_int(value: Any, default: int | None = None) -> int | None:
    if _blank(value):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        try:
            return int(float(value))
        except (TypeError, ValueError):
            return default


def order_from_fields(
    order_id: str,
    area: str,
    kind: str,
    *,
    fragile: bool = False,
    heavy: bool = False,
    bulky: bool = False,
    express: bool = False,
    vip: bool = False,
    window_start: int = 0,
    window_end: int = 3,
    areas: Iterable[str] | None = None,
) -> tuple[Order | None, str | None]:
    """Build one Order, or return an error string. Never raises on bad input."""
    oid = str(order_id).strip()
    destination = str(area).strip()
    item_type = str(kind).strip().lower()
    if not oid:
        return None, "An order needs an id."
    if not destination:
        return None, f"{oid}: pick a destination area."
    if areas is not None and destination not in set(areas):
        return None, f"{oid}: unknown area {destination}."
    if not item_type:
        return None, f"{oid}: pick an item type."
    start = _as_int(window_start, 0)
    end = _as_int(window_end, 3)
    if start is None or end is None:
        return None, f"{oid}: time slot must be a number from 0 to {SLOT_COUNT - 1}."
    if not (0 <= start < SLOT_COUNT and 0 <= end < SLOT_COUNT):
        return None, f"{oid}: time slot must sit between 0 and {SLOT_COUNT - 1}."
    if start > end:
        return None, f"{oid}: the slot window start cannot be after the end."
    return (
        Order(
            order_id=oid,
            area=destination,
            type=item_type,
            fragile=bool(fragile),
            heavy=bool(heavy),
            bulky=bool(bulky),
            express=bool(express),
            vip=bool(vip),
            window=(start, end),
        ),
        None,
    )


def orders_from_rows(
    rows: Iterable[dict[str, Any]], areas: Iterable[str]
) -> tuple[list[Order], list[str]]:
    """Turn editor rows into orders. Empty rows are skipped. Invalid rows are reported."""
    known = list(areas)
    orders: list[Order] = []
    errors: list[str] = []
    seen: set[str] = set()
    for row in rows:
        if all(_blank(row.get(key)) for key in ("id", "order_id", "area", "type")):
            continue
        order, error = order_from_fields(
            str(row.get("id") or row.get("order_id") or ""),
            str(row.get("area") or ""),
            str(row.get("type") or ""),
            fragile=_as_bool(row.get("fragile")),
            heavy=_as_bool(row.get("heavy")),
            bulky=_as_bool(row.get("bulky")),
            express=_as_bool(row.get("express")),
            vip=_as_bool(row.get("vip")),
            window_start=row.get("window_start", row.get("window start", 0)),
            window_end=row.get("window_end", row.get("window end", 3)),
            areas=known,
        )
        if error:
            errors.append(error)
            continue
        assert order is not None
        if order.order_id in seen:
            errors.append(f"Duplicate order id {order.order_id}.")
            continue
        seen.add(order.order_id)
        orders.append(order)
    return orders, errors


def rider_from_fields(
    rider_id: str,
    vehicle: str,
    capacity: Any,
    zones: Iterable[str] | str,
    *,
    max_items: Any = 8,
    shift_start: Any = 8,
    shift_end: Any = 18,
) -> tuple[Rider | None, str | None]:
    name = str(rider_id).strip()
    ride = str(vehicle).strip().lower()
    if not name:
        return None, "A rider needs a name."
    if ride not in VEHICLES:
        return None, f"{name}: vehicle must be bike or car."
    cap = _as_int(capacity, None)
    if cap is None or cap < 1:
        return None, f"{name}: capacity per slot must be at least 1."
    if isinstance(zones, str):
        zone_list = [part.strip() for part in zones.replace(",", ";").split(";") if part.strip()]
    else:
        zone_list = [str(part).strip() for part in zones if str(part).strip()]
    if not zone_list:
        return None, f"{name}: pick at least one zone."
    unknown = [zone for zone in zone_list if zone not in ZONES]
    if unknown:
        return None, f"{name}: unknown zone {', '.join(unknown)}."
    start = _as_int(shift_start, 0)
    end = _as_int(shift_end, 24)
    if start is None or end is None or not (0 <= start <= 24 and 0 <= end <= 24):
        return None, f"{name}: shift hours must be between 0 and 24."
    if start >= end:
        return None, f"{name}: shift start must be before shift end."
    cap_shift = _as_int(max_items, None)
    if cap_shift is not None and cap_shift < 1:
        return None, f"{name}: max items must be at least 1, or left blank."
    return (
        Rider(
            rider_id=name,
            vehicle=ride,  # type: ignore[arg-type]
            capacity=cap,
            zones=zone_list,  # type: ignore[arg-type]
            max_items=cap_shift,
            shift_start=start,
            shift_end=end,
        ),
        None,
    )


def riders_from_rows(rows: Iterable[dict[str, Any]]) -> tuple[list[Rider], list[str]]:
    riders: list[Rider] = []
    errors: list[str] = []
    seen: set[str] = set()
    for row in rows:
        if all(_blank(row.get(key)) for key in ("rider_id", "name", "vehicle")):
            continue
        rider, error = rider_from_fields(
            str(row.get("rider_id") or row.get("name") or ""),
            str(row.get("vehicle") or ""),
            row.get("capacity", row.get("capacity_per_slot", 1)),
            row.get("zones") or [],
            max_items=row.get("max_items", 8),
            shift_start=row.get("shift_start", 8),
            shift_end=row.get("shift_end", 18),
        )
        if error:
            errors.append(error)
            continue
        assert rider is not None
        if rider.rider_id in seen:
            errors.append(f"Duplicate rider {rider.rider_id}.")
            continue
        seen.add(rider.rider_id)
        riders.append(rider)
    return riders, errors


def depot_distances_finite(graph: Graph, depot: str, area: str) -> bool:
    distance = shortest_distances(graph, depot).get(area, math.inf)
    return math.isfinite(distance)

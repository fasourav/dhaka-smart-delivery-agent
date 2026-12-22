# ------------------------------------------------------------
# Owner: Joty (Part 2 - Scheduling, Logic, Priority Rules & Live Editing)
# File: app/live_controls.py - Live editors for orders, riders, and blocked roads
# Uses Joty's modules/live helpers and Fardin's shared Order/Rider types
# ------------------------------------------------------------

"""Live editors for orders, riders, and blocked roads on Agent Run."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from agent.models import Order, Rider
from modules.live.state import (
    ORDER_TYPES,
    VEHICLES,
    ZONES,
    clone_orders,
    clone_riders,
    next_order_id,
    order_from_fields,
    orders_from_rows,
    parse_road_label,
    rider_from_fields,
    riders_from_rows,
    road_label,
)


def _rev() -> int:
    return int(st.session_state.get("live_rev", 0))


def bump_live_rev() -> None:
    st.session_state.live_rev = _rev() + 1


def ensure_live_state(default_orders: list[Order], default_riders: list[Rider]) -> None:
    if "live_orders" not in st.session_state:
        st.session_state.live_orders = clone_orders(default_orders)
    if "live_riders" not in st.session_state:
        st.session_state.live_riders = clone_riders(default_riders)
    if "live_inactive" not in st.session_state:
        st.session_state.live_inactive = []
    if "blocked_roads" not in st.session_state:
        st.session_state.blocked_roads = []
    if "live_rev" not in st.session_state:
        st.session_state.live_rev = 0


def reset_live_state(default_orders: list[Order], default_riders: list[Rider]) -> None:
    st.session_state.live_orders = clone_orders(default_orders)
    st.session_state.live_riders = clone_riders(default_riders)
    st.session_state.live_inactive = []
    st.session_state.blocked_roads = []
    bump_live_rev()


def _orders_frame(orders: list[Order]) -> pd.DataFrame:
    rows = [
        {
            "id": order.order_id,
            "area": order.area,
            "type": order.type,
            "fragile": bool(order.fragile),
            "heavy": bool(order.heavy),
            "bulky": bool(order.bulky),
            "express": bool(order.express),
            "vip": bool(order.vip),
            "window_start": int(order.window[0]),
            "window_end": int(order.window[1]),
        }
        for order in orders
    ]
    columns = [
        "id",
        "area",
        "type",
        "fragile",
        "heavy",
        "bulky",
        "express",
        "vip",
        "window_start",
        "window_end",
    ]
    return pd.DataFrame(rows, columns=columns)


def _riders_frame(riders: list[Rider]) -> pd.DataFrame:
    rows = [
        {
            "rider_id": rider.rider_id,
            "vehicle": rider.vehicle,
            "capacity": int(rider.capacity),
            "zones": ";".join(rider.zones),
            "max_items": rider.max_items if rider.max_items is not None else "",
            "shift_start": int(rider.shift_start),
            "shift_end": int(rider.shift_end),
        }
        for rider in riders
    ]
    columns = [
        "rider_id",
        "vehicle",
        "capacity",
        "zones",
        "max_items",
        "shift_start",
        "shift_end",
    ]
    return pd.DataFrame(rows, columns=columns)


def render_live_controls(areas: list[str], road_labels: list[str], slot_labels: list[str]) -> None:
    """Expandable editors. Writes valid edits straight into session state."""
    rev = _rev()
    with st.expander("Edit orders, riders & roads", expanded=False):
        st.caption(
            "Changes here rebuild the plan, the map, and the rider sheets. "
            "Load demo example puts the original six orders, four riders, and open roads back."
        )
        orders_tab, riders_tab, roads_tab = st.tabs(["Orders", "Riders", "Roads"])
        with orders_tab:
            _render_orders(areas, slot_labels, rev)
        with riders_tab:
            _render_riders(rev)
        with roads_tab:
            _render_roads(road_labels, rev)


def _render_orders(areas: list[str], slot_labels: list[str], rev: int) -> None:
    live_orders: list[Order] = list(st.session_state.live_orders)
    st.markdown("**Add an order**")
    next_id = next_order_id(live_orders)
    a1, a2, a3, a4 = st.columns(4)
    custom_id = a1.text_input("Order id", value=next_id, key=f"add_order_id_{rev}")
    area = a2.selectbox("Destination", options=areas, key=f"add_order_area_{rev}")
    kind = a3.selectbox("Item / category", options=list(ORDER_TYPES), key=f"add_order_type_{rev}")
    weight = a4.selectbox("Weight", options=["normal", "heavy"], key=f"add_order_weight_{rev}")
    b1, b2, b3, b4, b5 = st.columns(5)
    express = b1.checkbox("Express", key=f"add_order_express_{rev}")
    vip = b2.checkbox("VIP", key=f"add_order_vip_{rev}")
    fragile = b3.checkbox("Fragile", key=f"add_order_fragile_{rev}")
    bulky = b4.checkbox("Bulky", key=f"add_order_bulky_{rev}")
    window = b5.selectbox(
        "Time slot",
        options=list(range(len(slot_labels))),
        format_func=lambda index: f"{index}: {slot_labels[index]}",
        key=f"add_order_slot_{rev}",
    )
    if st.button("Add order", key=f"add_order_btn_{rev}"):
        order, error = order_from_fields(
            custom_id,
            area,
            kind,
            fragile=fragile,
            heavy=weight == "heavy",
            bulky=bulky,
            express=express,
            vip=vip,
            window_start=int(window),
            window_end=int(window),
            areas=areas,
        )
        if error:
            st.error(error)
        elif any(existing.order_id == order.order_id for existing in live_orders):
            st.error(f"Order id {order.order_id} is already in the list.")
        else:
            st.session_state.live_orders = [*live_orders, order]
            bump_live_rev()
            st.rerun()

    st.markdown("**Edit or delete orders**")
    if not live_orders:
        st.info("No orders in the live list. Add one above, or click Load demo example.")
        return

    edited = st.data_editor(
        _orders_frame(live_orders),
        hide_index=True,
        width="stretch",
        num_rows="dynamic",
        key=f"orders_editor_{rev}",
        column_config={
            "id": st.column_config.TextColumn("id", required=True),
            "area": st.column_config.SelectboxColumn("area", options=areas, required=True),
            "type": st.column_config.SelectboxColumn(
                "type", options=list(ORDER_TYPES), required=True
            ),
            "window_start": st.column_config.NumberColumn(
                "window start", min_value=0, max_value=3, step=1
            ),
            "window_end": st.column_config.NumberColumn(
                "window end", min_value=0, max_value=3, step=1
            ),
        },
    )
    parsed, errors = orders_from_rows(edited.to_dict("records"), areas)
    if errors:
        st.warning("Some order rows were ignored: " + " ".join(errors))
    else:
        st.session_state.live_orders = parsed

    st.caption("Delete removes that order in one click.")
    for order in list(st.session_state.live_orders):
        cols = st.columns([3, 1])
        cols[0].write(f"{order.order_id} → {order.area} ({order.type})")
        if cols[1].button("Delete", key=f"delete_order_{order.order_id}_{rev}"):
            st.session_state.live_orders = [
                item for item in st.session_state.live_orders if item.order_id != order.order_id
            ]
            bump_live_rev()
            st.rerun()


def _render_riders(rev: int) -> None:
    live_riders: list[Rider] = list(st.session_state.live_riders)
    inactive: list[str] = list(st.session_state.live_inactive)
    st.markdown("**Turn riders on or off**")
    if not live_riders:
        st.warning("No riders in the live list. Add a rider below, or click Load demo example.")
    for rider in live_riders:
        checked = st.checkbox(
            f"{rider.rider_id} · {rider.vehicle} · {', '.join(rider.zones)} · "
            f"capacity {rider.capacity}/slot",
            value=rider.rider_id not in inactive,
            key=f"rider_active_{rider.rider_id}_{rev}",
        )
        if checked and rider.rider_id in inactive:
            inactive = [name for name in inactive if name != rider.rider_id]
            st.session_state.live_inactive = inactive
        elif not checked and rider.rider_id not in inactive:
            inactive = [*inactive, rider.rider_id]
            st.session_state.live_inactive = inactive
        if st.button("Delete rider", key=f"delete_rider_{rider.rider_id}_{rev}"):
            st.session_state.live_riders = [
                item for item in live_riders if item.rider_id != rider.rider_id
            ]
            st.session_state.live_inactive = [
                name for name in st.session_state.live_inactive if name != rider.rider_id
            ]
            bump_live_rev()
            st.rerun()

    st.markdown("**Edit rider details**")
    if live_riders:
        edited = st.data_editor(
            _riders_frame(live_riders),
            hide_index=True,
            width="stretch",
            num_rows="dynamic",
            key=f"riders_editor_{rev}",
            column_config={
                "vehicle": st.column_config.SelectboxColumn("vehicle", options=list(VEHICLES)),
                "capacity": st.column_config.NumberColumn("capacity / slot", min_value=1, step=1),
                "shift_start": st.column_config.NumberColumn(
                    "shift start", min_value=0, max_value=24, step=1
                ),
                "shift_end": st.column_config.NumberColumn(
                    "shift end", min_value=0, max_value=24, step=1
                ),
            },
        )
        parsed, errors = riders_from_rows(edited.to_dict("records"))
        if errors:
            st.warning("Some rider rows were ignored: " + " ".join(errors))
        else:
            st.session_state.live_riders = parsed
            kept = {rider.rider_id for rider in parsed}
            st.session_state.live_inactive = [
                name for name in st.session_state.live_inactive if name in kept
            ]

    st.markdown("**Add a rider**")
    c1, c2, c3 = st.columns(3)
    name = c1.text_input("Name", key=f"add_rider_name_{rev}")
    vehicle = c2.selectbox("Vehicle", options=list(VEHICLES), key=f"add_rider_vehicle_{rev}")
    capacity = c3.number_input(
        "Capacity per slot", min_value=1, max_value=8, value=1, key=f"add_rider_cap_{rev}"
    )
    d1, d2, d3 = st.columns(3)
    zones = d1.multiselect(
        "Zones", options=list(ZONES), default=list(ZONES), key=f"add_rider_zones_{rev}"
    )
    max_items = d2.number_input(
        "Max items in shift", min_value=1, max_value=20, value=8, key=f"add_rider_max_{rev}"
    )
    shift = d3.slider("Shift hours", 0, 24, (8, 18), key=f"add_rider_shift_{rev}")
    if st.button("Add rider", key=f"add_rider_btn_{rev}"):
        rider, error = rider_from_fields(
            name,
            vehicle,
            capacity,
            zones,
            max_items=max_items,
            shift_start=shift[0],
            shift_end=shift[1],
        )
        if error:
            st.error(error)
        elif any(existing.rider_id == rider.rider_id for existing in st.session_state.live_riders):
            st.error(f"Rider {rider.rider_id} is already in the list.")
        else:
            st.session_state.live_riders = [*st.session_state.live_riders, rider]
            bump_live_rev()
            st.rerun()


def _render_roads(road_labels: list[str], rev: int) -> None:
    current = [road_label(start, end) for start, end in st.session_state.blocked_roads]
    chosen = st.multiselect(
        "Blocked roads",
        options=road_labels,
        default=[label for label in current if label in road_labels],
        key=f"blocked_roads_{rev}",
        help="Closed roads are removed from the graph before the agent plans.",
    )
    parsed = []
    for label in chosen:
        pair = parse_road_label(label)
        if pair is not None:
            parsed.append(pair)
    st.session_state.blocked_roads = parsed
    if st.button("Unblock all roads", key=f"unblock_roads_{rev}"):
        st.session_state.blocked_roads = []
        bump_live_rev()
        st.rerun()
    if parsed:
        st.caption("Closed: " + ", ".join(road_label(start, end) for start, end in parsed))
    else:
        st.caption("Every road is open.")

# ------------------------------------------------------------
# Owner: Fardin (Integration, Main Screen, Re-planning & Testing)
# File: app/Home.py - Agent Run home page
# Calls Fardin's controller; live editors are Joty; map/search/viz are Taha; plan summary is Hamim
# ------------------------------------------------------------

"""Agent Run is the home page. The technique pages sit under 'How it works'."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st

from agent.controller import DeliveryAgent
from agent.models import Conditions
from app.common import boot, config, graph, orders, orders_frame, riders, show_figure, slots
# Live order/rider/road editors (Joty, Part 2)
from app.live_controls import (
    bump_live_rev,
    ensure_live_state,
    render_live_controls,
    reset_live_state,
)
from app.widgets import style_orders, think_player, why_title
from modules.export.sheets import plan_csv, rider_sheet_pdf
from modules.live.state import (
    DEMO_DEPOT,
    DEMO_HOUR,
    DEMO_RAIN,
    DEMO_TRAFFIC,
    active_riders,
    blocked_key,
    clone_orders,
    graph_with_blocked_roads,
    list_road_labels,
    orders_from_key,
    orders_key,
    riders_from_key,
    riders_key,
    road_label,
    split_reachable_orders,
)
from modules.plan.summary import what_if
from modules.search.informed import astar
from modules.search.playback import search_frames, tour_frames
from modules.viz.plots import draw_graph
from modules.viz.real_map import area_briefs, dhaka_map

PAGES = Path(__file__).resolve().parent / "pages"
# The what-if panel measures every slider move against this fixed demo day.
BASELINE = (DEMO_TRAFFIC, DEMO_HOUR, DEMO_RAIN, DEMO_DEPOT)


@st.cache_data(show_spinner=False)
def cached_baseline():
    """The rehearsed demo day. Live edits never change this plan."""
    agent = DeliveryAgent(graph(), config())
    return agent.run(
        orders(),
        riders(),
        slots(),
        Conditions(float(DEMO_TRAFFIC), int(DEMO_HOUR), bool(DEMO_RAIN)),
        depot=DEMO_DEPOT,
    )


@st.cache_data(show_spinner=False)
def cached_plan(
    traffic: int,
    hour: int,
    rain: bool,
    depot: str,
    orders_fp: tuple,
    riders_fp: tuple,
    blocked_fp: tuple,
):
    """Run the agent once per live combination, then reuse that plan."""
    live_graph = graph_with_blocked_roads(graph(), blocked_fp)
    agent = DeliveryAgent(live_graph, config())
    return agent.run(
        orders_from_key(orders_fp),
        riders_from_key(riders_fp),
        slots(),
        Conditions(float(traffic), int(hour), bool(rain)),
        depot=depot,
        graph=live_graph,
    )


def _sync_chat_into_live(new_state: dict) -> None:
    """Copy chat actions back onto the live orders, roads, and sliders."""
    if new_state.get("orders") is not None:
        st.session_state.live_orders = clone_orders(new_state["orders"])
    blocked = []
    for item in new_state.get("blocked") or []:
        if isinstance(item, (list, tuple)) and len(item) == 2:
            blocked.append((str(item[0]), str(item[1])))
    st.session_state.blocked_roads = blocked
    conditions = new_state.get("conditions")
    if conditions is not None:
        st.session_state.traffic = int(conditions.traffic)
        st.session_state.rain = bool(conditions.rain)
        st.session_state.hour = int(conditions.hour)


def agent_run() -> None:
    """The full pipeline. This is the page served at the root URL."""
    boot(
        "Agent Run",
        "This page is the whole agent. The cards at the top compare the current "
        "sliders with the demo baseline (traffic 55, 11:00, raining, Karwan Bazar). "
        "Open Settings (top right) and choose Light or Dark. Both themes are set in "
        ".streamlit/config.toml.",
    )

    if "traffic" not in st.session_state:
        st.session_state.traffic = DEMO_TRAFFIC
        st.session_state.hour = DEMO_HOUR
        st.session_state.rain = DEMO_RAIN
        st.session_state.depot = DEMO_DEPOT
    ensure_live_state(orders(), riders())
    pending = st.session_state.pop("chat_pending", None)
    if pending is not None:
        # Apply chat edits before the sliders and editors are drawn.
        _sync_chat_into_live(pending)
        bump_live_rev()

    if st.button("Load demo example"):
        st.session_state.traffic = DEMO_TRAFFIC
        st.session_state.hour = DEMO_HOUR
        st.session_state.rain = DEMO_RAIN
        st.session_state.depot = DEMO_DEPOT
        reset_live_state(orders(), riders())
        st.session_state.chat_log = []
        st.session_state.pop("chat_state", None)
        st.session_state.pop("chat_pending", None)
        st.rerun()

    left, mid, right, depot_col = st.columns(4)
    traffic = left.slider("Traffic %", 0, 100, key="traffic")
    hour = mid.slider("Start hour", 0, 23, key="hour")
    rain = right.checkbox("Raining", key="rain")
    depot = depot_col.selectbox("Depot", options=list(graph().adj), key="depot")

    render_live_controls(list(graph().adj), list_road_labels(graph()), slots())

    live_orders = list(st.session_state.live_orders)
    live_riders = list(st.session_state.live_riders)
    inactive = list(st.session_state.live_inactive)
    working_riders = active_riders(live_riders, inactive)
    blocked = blocked_key(st.session_state.blocked_roads)
    live_graph = graph_with_blocked_roads(graph(), blocked)
    _reachable_orders, skipped_orders = split_reachable_orders(live_graph, depot, live_orders)

    if not live_orders:
        st.info(
            "No orders to plan. Add an order under Edit orders, riders & roads, "
            "or click Load demo example to restore the demo batch."
        )
    if skipped_orders:
        names = ", ".join(sorted({order.area for order in skipped_orders}))
        st.warning(
            f"Unreachable from {depot}: {names}. "
            "Those destinations are cut off by the blocked roads, so they were left out of this plan."
        )
    if live_orders and not working_riders:
        st.warning(
            "No riders are active. Turn a rider on, or add a rider, so orders can be assigned."
        )

    st.button("Run agent", type="primary")
    plan = cached_plan(
        int(traffic),
        int(hour),
        bool(rain),
        depot,
        orders_key(live_orders),
        riders_key(working_riders),
        blocked,
    )
    baseline = cached_baseline()
    diff = what_if(plan, baseline)
    label = "vs demo baseline"

    if plan.schedule.assignment is None and live_orders and working_riders:
        st.warning(plan.schedule.message or "The rider schedule has no solution for this batch.")
    elif plan.schedule.assignment is not None and live_orders:
        assigned = set(plan.schedule.assignment)
        missing = [order.order_id for order in plan.orders if order.order_id not in assigned]
        if missing:
            st.warning(
                "Some orders could not be given a rider with the current capacity: "
                + ", ".join(missing)
                + "."
            )

    st.subheader("Today")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total km", f"{diff['km']:.1f} km", delta=f"{diff['km_delta']:+.1f} km {label}")
    c2.metric(
        "Predicted on time",
        f"{diff['on_time_pct']:.1f}%",
        delta=f"{diff['on_time_delta']:+.1f} pp {label}",
    )
    c3.metric("Urgent orders", diff["urgent"], delta=f"{diff['urgent_delta']:+d} {label}")
    c4.metric("Riders busy", diff["riders_busy"], delta=f"{diff['riders_delta']:+d} {label}")

    st.subheader("What if?")
    st.caption(
        "Move the sliders. Delay, late-risk, and utility update against the demo baseline. "
        "The route only changes when the depot, the orders, the riders, or the roads change, "
        "because rain and traffic do not rebuild tours. "
        "Repeated slider values are cached, so the second visit is instant."
    )
    route_note = "same tours" if diff["route_same"] else "tours changed"
    # Every cell is text so Arrow does not mix numbers and words in one column.
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "measure": "Fuzzy delay (min)",
                    "now": f"{diff['delay_min']:.2f}",
                    "change": f"{diff['delay_delta']:+.2f}",
                },
                {
                    "measure": "Mean P(late)",
                    "now": f"{diff['mean_p_late']:.3f}",
                    "change": f"{diff['late_delta']:+.3f}",
                },
                {
                    "measure": "Utility U",
                    "now": f"{diff['utility']:.2f}",
                    "change": f"{diff['utility_delta']:+.2f}",
                },
                {
                    "measure": "Route",
                    "now": route_note,
                    "change": "0" if diff["route_same"] else "changed",
                },
            ]
        ),
        hide_index=True,
        width="stretch",
    )

    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Fuzzy delay", f"{plan.fuzzy_delay_min:.2f} min")
    d2.metric("Utility U", f"{plan.utility:.2f}")
    d3.metric("CSP", "solved" if plan.schedule.assignment else "no solution")
    d4.metric("Orders", len(plan.orders))

    st.write(
        f"Route method: **{plan.tour.method}**. " + " → ".join([depot, *plan.tour.order, depot])
    )
    if blocked:
        st.caption(
            "Blocked roads: "
            + ", ".join(road_label(start, end) for start, end in blocked)
            + ". The dashed red lines on the maps are closed."
        )

    st.subheader("Orders")
    if live_orders:
        st.dataframe(style_orders(orders_frame(live_orders)), hide_index=True, width="stretch")
    else:
        st.info("The orders table is empty.")

    map_col, table_col = st.columns([1, 1])
    with map_col:
        show_figure(
            draw_graph(
                graph(),
                plan.tour.full_path,
                "Planned tour",
                blocked=list(blocked),
            )
        )
    with table_col:
        st.subheader("Decisions")
        frame = orders_frame(plan.orders)
        if plan.schedule.assignment:
            labels = slots()
            frame["rider"] = [
                (
                    f"{plan.schedule.assignment[row.order_id][0]} @ "
                    f"{labels[plan.schedule.assignment[row.order_id][1]]}"
                    if row.order_id in plan.schedule.assignment
                    else "unassigned"
                )
                for row in plan.orders
            ]
        if plan.orders:
            st.dataframe(style_orders(frame), hide_index=True, width="stretch")
        else:
            st.info("No planned orders to show.")

    st.subheader("Rider tours")
    tour_rows = [
        {"rider": rider_id, "km": tour.cost_km, "stops": " → ".join(tour.order)}
        for rider_id, tour in plan.rider_tours.items()
    ]
    st.dataframe(tour_rows, hide_index=True, width="stretch")
    from streamlit_folium import st_folium

    st_folium(
        dhaka_map(
            graph(),
            plan.rider_tours,
            depot,
            area_briefs(plan, slots()),
            blocked=list(blocked),
        ),
        height=480,
        width=None,
        returned_objects=[],
        key="agent_map",
    )
    st.caption(
        "Dot colour is the most urgent order in that area (red urgent, orange high, grey normal). "
        "Click a dot for the rider, the ETA, and a short why. Lines are one colour per rider. "
        "Dashed red lines are blocked roads."
    )

    csv_col, pdf_col = st.columns(2)
    csv_col.download_button(
        "Download plan CSV",
        data=plan_csv(plan, slots()),
        file_name="plan.csv",
        mime="text/csv",
    )
    pdf_col.download_button(
        "Download rider sheet PDF",
        data=rider_sheet_pdf(plan, slots()),
        file_name="rider-sheet.pdf",
        mime="application/pdf",
    )

    with st.expander("Watch the agent think"):
        st.caption(
            "Play steps through A* from the depot to the first order. "
            "Each step shows the frontier, the explored set, and f = g + h. "
            "The second player grows the tour one area at a time."
        )
        goal = plan.orders[0].area if plan.orders else depot
        if goal != depot:
            trace = astar(live_graph, depot, goal)
            think_player(search_frames(trace), "agent_astar", "search")
        think_player(tour_frames(plan.tour.full_path), "agent_tour", "tour")

    st.subheader("Why?")
    for card in plan.explanations:
        with st.expander(why_title(card)):
            st.markdown("**Expert rules:** " + ", ".join(card["expert_rules"]))
            st.markdown("**Prolog:**")
            st.code("\n".join(card["prolog"][:6]) or "(no proof)")
            st.markdown("**Fuzzy rules that fired**")
            st.dataframe(card["fuzzy_rules"], hide_index=True, width="stretch")
            bayes = card["bayes"]
            st.markdown(
                f"**Bayes:** rain={bayes['rain']}, rush={bayes['rush']}, "
                f"P(late)={bayes['posterior']:.3f} "
                f"(numerator {bayes['numerator']:.3f} / evidence {bayes['evidence']:.3f})."
            )
            ml = card["ml"]
            if ml["p_late"] is not None:
                st.markdown(
                    f"**Neural net P(late):** {ml['p_late']:.3f}. Features: `{ml['features']}`"
                )
            st.markdown("**CSP**")
            for line in card["csp"]:
                st.write("• " + line)

    st.subheader("Why the agent decided this")
    for line in plan.log:
        st.write("• " + line)

    st.subheader("Manager chat")
    st.caption(
        "No internet model. The box matches a few sentence patterns. Try the examples in the help reply. "
        "Adding an order or blocking a road here updates the live tables and the map."
    )
    if "chat_log" not in st.session_state:
        st.session_state.chat_log = []
    st.session_state.chat_state = {
        "orders": clone_orders(live_orders),
        "conditions": Conditions(traffic, hour, rain),
        "blocked": list(blocked),
        "areas": list(graph().adj),
        "plan": plan,
        "graph": live_graph,
        "riders_live": working_riders,
    }
    typed = st.text_input("Message", key="chat_text", placeholder="why is o1 urgent?")
    if st.button("Send"):
        from modules.chat.parser import apply_chat

        reply, new_state = apply_chat(
            typed,
            st.session_state.chat_state,
            DeliveryAgent(live_graph, config()),
            working_riders,
            slots(),
            depot,
        )
        st.session_state.chat_pending = new_state
        st.session_state.chat_log.append((typed, reply))
        st.rerun()
    for message, reply in st.session_state.chat_log[-6:]:
        st.markdown(f"**You:** {message}")
        st.text(reply)


st.set_page_config(page_title="Dhaka Smart Delivery Agent", page_icon="🛵", layout="wide")

page = st.navigation(
    {
        "": [st.Page(agent_run, title="Agent Run", icon="🛵", default=True)],
        "How it works": [
            st.Page(PAGES / "01_Agent_PEAS.py", title="Agent PEAS", icon="📋"),
            st.Page(PAGES / "02_Dhaka_Area_Map.py", title="Map", icon="🗺️"),
            st.Page(PAGES / "03_Uninformed_Search.py", title="Uninformed Search", icon="🔎"),
            st.Page(PAGES / "04_Informed_Search.py", title="Informed Search", icon="⭐"),
            st.Page(PAGES / "05_TSP_GA.py", title="TSP GA", icon="🧬"),
            st.Page(PAGES / "06_CSP.py", title="CSP", icon="🧩"),
            st.Page(PAGES / "07_First_Order_Logic.py", title="First Order Logic", icon="📘"),
            st.Page(PAGES / "08_Expert_System.py", title="Expert System", icon="🧠"),
            st.Page(PAGES / "09_Uncertainty.py", title="Uncertainty", icon="🎲"),
            st.Page(PAGES / "10_Fuzzy_Logic.py", title="Fuzzy Logic", icon="🌫️"),
            st.Page(PAGES / "11_Machine_Learning.py", title="Machine Learning", icon="📈"),
            st.Page(PAGES / "12_Game_Search.py", title="Game Search", icon="♟️"),
            st.Page(PAGES / "13_Day_and_Learning.py", title="Day and learning", icon="📅"),
            st.Page(PAGES / "14_Manager_Chat.py", title="Manager chat", icon="💬"),
            st.Page(PAGES / "15_Algorithm_Comparison.py", title="Compare algorithms", icon="📊"),
        ],
    },
    expanded=True,
)
page.run()

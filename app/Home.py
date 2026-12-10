"""Agent Run is the home page. The technique pages sit under 'How it works'."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st

from agent.controller import DeliveryAgent
from agent.models import Conditions
from app.common import boot, config, graph, orders, orders_frame, riders, show_figure, slots
from app.widgets import style_orders, think_player, why_title
from modules.export.sheets import plan_csv, rider_sheet_pdf
from modules.plan.summary import what_if
from modules.search.informed import astar
from modules.search.playback import search_frames, tour_frames
from modules.viz.plots import draw_graph
from modules.viz.real_map import area_briefs, dhaka_map

PAGES = Path(__file__).resolve().parent / "pages"
# The what-if panel measures every slider move against this fixed demo day.
BASELINE = (55, 11, True, "Karwan Bazar")


@st.cache_data(show_spinner=False)
def cached_plan(traffic: int, hour: int, rain: bool, depot: str):
    """Run the agent once per slider combination, then reuse that plan."""
    agent = DeliveryAgent(graph(), config())
    return agent.run(
        orders(),
        riders(),
        slots(),
        Conditions(float(traffic), int(hour), bool(rain)),
        depot=depot,
    )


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
        st.session_state.traffic = 55
        st.session_state.hour = 11
        st.session_state.rain = True
        st.session_state.depot = "Karwan Bazar"

    if st.button("Load demo example"):
        st.session_state.traffic = 55
        st.session_state.hour = 11
        st.session_state.rain = True
        st.session_state.depot = "Karwan Bazar"
        st.rerun()

    left, mid, right, depot_col = st.columns(4)
    traffic = left.slider("Traffic %", 0, 100, key="traffic")
    hour = mid.slider("Start hour", 0, 23, key="hour")
    rain = right.checkbox("Raining", key="rain")
    depot = depot_col.selectbox("Depot", options=list(graph().adj), key="depot")

    st.button("Run agent", type="primary")
    plan = cached_plan(int(traffic), int(hour), bool(rain), depot)
    baseline = cached_plan(*BASELINE)
    diff = what_if(plan, baseline)
    label = "vs demo baseline"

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
        "The route only changes when the depot changes, because rain and traffic do not rebuild tours. "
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

    st.subheader("Orders")
    st.dataframe(style_orders(orders_frame(orders())), hide_index=True, width="stretch")

    map_col, table_col = st.columns([1, 1])
    with map_col:
        show_figure(draw_graph(graph(), plan.tour.full_path, "Planned tour"))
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
        st.dataframe(style_orders(frame), hide_index=True, width="stretch")

    st.subheader("Rider tours")
    tour_rows = [
        {"rider": rider_id, "km": tour.cost_km, "stops": " → ".join(tour.order)}
        for rider_id, tour in plan.rider_tours.items()
    ]
    st.dataframe(tour_rows, hide_index=True, width="stretch")
    from streamlit_folium import st_folium

    st_folium(
        dhaka_map(graph(), plan.rider_tours, depot, area_briefs(plan, slots())),
        height=480,
        width=None,
        returned_objects=[],
        key="agent_map",
    )
    st.caption(
        "Dot colour is the most urgent order in that area (red urgent, orange high, grey normal). "
        "Click a dot for the rider, the ETA, and a short why. Lines are one colour per rider."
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
            trace = astar(graph(), depot, goal)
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
        "No internet model. The box matches a few sentence patterns. Try the examples in the help reply."
    )
    if "chat_log" not in st.session_state:
        st.session_state.chat_log = []
    if "chat_state" not in st.session_state:
        st.session_state.chat_state = {
            "orders": orders(),
            "conditions": Conditions(traffic, hour, rain),
            "blocked": [],
            "areas": list(graph().adj),
            "plan": plan,
            "graph": graph(),
        }
    st.session_state.chat_state["plan"] = st.session_state.chat_state.get("plan") or plan
    st.session_state.chat_state["riders_live"] = riders()
    typed = st.text_input("Message", key="chat_text", placeholder="why is o1 urgent?")
    if st.button("Send"):
        from modules.chat.parser import apply_chat

        reply, new_state = apply_chat(
            typed,
            st.session_state.chat_state,
            DeliveryAgent(graph(), config()),
            riders(),
            slots(),
            depot,
        )
        st.session_state.chat_state = new_state
        st.session_state.chat_log.append((typed, reply))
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
